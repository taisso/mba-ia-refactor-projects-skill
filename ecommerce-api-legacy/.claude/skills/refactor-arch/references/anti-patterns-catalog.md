# Catálogo de Anti-patterns (Fase 2)

Cada entrada tem: **ID**, **severidade**, **sinais de detecção** (agnósticos + exemplos por stack), **não é finding quando**, e o **padrão do playbook** que corrige.

Escala de severidade:
- **CRITICAL** — falha grave de segurança ou arquitetura: expõe dados/credenciais, permite injeção, ou viola totalmente a separação de responsabilidades.
- **HIGH** — forte violação de MVC/SOLID que dificulta muito manutenção e testes.
- **MEDIUM** — padronização, duplicação, performance moderada, validação/erros mal tratados, APIs deprecated.
- **LOW** — legibilidade, nomes, magic numbers, logging improvisado, código morto.

> Os comandos `grep` são pontos de partida. **Sempre leia o trecho** para confirmar antes de registrar.

## Índice

| ID | Anti-pattern | Severidade | Playbook |
|---|---|---|---|
| AP-01 | SQL Injection (query por concatenação/interpolação) | CRITICAL | P-01 |
| AP-02 | Credenciais / segredos hardcoded e debug ligado | CRITICAL | P-02 |
| AP-03 | God Class / God Module | CRITICAL | P-03 |
| AP-04 | Armazenamento inseguro de senha (plaintext, MD5/SHA1, "hash" caseiro) | CRITICAL | P-04 |
| AP-05 | Exposição de dados sensíveis (senha/hash/segredo em resposta ou log) | CRITICAL | P-05 |
| AP-06 | Endpoint perigoso sem autenticação (SQL arbitrário, reset, admin) | CRITICAL | P-06 |
| AP-07 | Regra de negócio na rota / camada de dados (fat route, anemic layers) | HIGH | P-09 |
| AP-08 | Estado global mutável / acoplamento sem injeção de dependência | HIGH | P-11 |
| AP-09 | Operação multi-etapa sem transação / callback hell | HIGH | P-10 |
| AP-10 | Autenticação falsa ou ausente em rotas que exigem identidade | HIGH | P-06 |
| AP-11 | Query N+1 | MEDIUM | P-07 |
| AP-12 | Tratamento de erro genérico/disperso, sem handler central | MEDIUM | P-08 |
| AP-13 | Validação de entrada ausente ou duplicada | MEDIUM | P-15 |
| AP-14 | Uso de API deprecated / obsoleta | MEDIUM | P-12 |
| AP-15 | Lógica / serialização duplicada | MEDIUM | P-15 |
| AP-16 | Magic numbers e strings soltas | LOW | P-13 |
| AP-17 | `print`/`console.log` como logging | LOW | P-14 |
| AP-18 | Nomes ruins, imports mortos e estilo obsoleto | LOW | P-16 |

---

## AP-01 — SQL Injection · CRITICAL

**Sinais:**
- Query montada com `+`, f-string, `%`, `.format()` ou template literal contendo valor vindo de request/parâmetro.
- `cursor.execute("... " + str(x))`, `execute(f"... {x}")`, `db.run(\`... ${x}\`)`, `"... WHERE id = " + id`.
- `LIKE '%" + termo + "%'` em buscas.

```bash
grep -rnE "execute\((f?\"|')[^\"']*(SELECT|INSERT|UPDATE|DELETE)[^\"']*(\"|')\s*\+|execute\(f\"|\.format\(" --include=*.py .
grep -rnE "\.(run|get|all|query|exec)\(\s*(\`[^\`]*\\\$\{|['\"][^'\"]*['\"]\s*\+)" --include=*.js .
```

**Não é finding quando:** a query usa placeholders (`?`, `%s`, `:nome`, `$1`) e os valores vão em tupla/array separado; ou quando é ORM sem SQL cru.

**Impacto:** leitura/alteração/remoção arbitrária do banco; bypass de login.

## AP-02 — Credenciais / segredos hardcoded · CRITICAL

**Sinais:**
- Literais atribuídos a `SECRET_KEY`, `password`, `pass`, `pwd`, `token`, `api_key`, `apiKey`, `*_KEY`, `smtp*`, `dbPass`, chaves com prefixo `pk_live`, `sk_live`.
- `DEBUG = True`, `app.run(debug=True)` fixos no código (debug expõe console interativo).
- Seeds com senhas reais em código de produção.

```bash
grep -rniE "(secret|passw|pwd|pass|token|api_?key|gateway|smtp)[a-z_]*['\"]?\s*[:=]\s*['\"][^'\"]{3,}" --include=*.py --include=*.js .
grep -rnE "debug\s*=\s*True|DEBUG['\"]?\]?\s*=\s*True" --include=*.py .
```

**Não é finding quando:** o valor vem de `os.environ`/`process.env`/arquivo de config fora do VCS e o default é vazio ou gerado em runtime.

## AP-03 — God Class / God Module · CRITICAL

**Sinais:**
- Uma classe/arquivo que acumula **3+** destas responsabilidades: conexão/schema do banco, seed, registro de rotas, validação de request, regra de negócio, serialização, integração externa.
- Arquivo com funções de vários domínios (produtos + usuários + pedidos + relatórios) sem separação.
- Classes chamadas `Manager`, `AppManager`, `Utils`, `Helper` com centenas de linhas.

**Como medir:** liste as responsabilidades encontradas no arquivo e os domínios atendidos; cite o intervalo de linhas (`arquivo:1-N`).

**Não é finding quando:** o arquivo é um composition root que só instancia e conecta camadas.

## AP-04 — Armazenamento inseguro de senha · CRITICAL

**Sinais:**
- Senha gravada/comparada como texto: `WHERE senha = '...'`, `INSERT ... senha` com o valor recebido.
- `hashlib.md5`, `hashlib.sha1`, `sha256` sem salt/iterações; `crypto.createHash('md5'|'sha1')`.
- Funções caseiras: base64, loops de concatenação, "badCrypto".

```bash
grep -rnE "md5|sha1\(|createHash\(|base64|b64encode" --include=*.py --include=*.js .
```

**Recomendação:** algoritmo de derivação lento com salt (scrypt, bcrypt, argon2, pbkdf2).

## AP-05 — Exposição de dados sensíveis · CRITICAL

**Sinais:**
- Serializador (`to_dict`, `toJSON`, dict manual) incluindo `password`/`senha`/`pass`/hash.
- Endpoint de health/info devolvendo `secret_key`, `db_path`, `debug`.
- Log com número de cartão, senha, token ou chave (`print(... senha)`, `console.log(\`...${cc}...${key}\`)`).
- Mensagem de exceção crua devolvida ao cliente (`str(e)`) — registre como AP-12 se for o único problema.

## AP-06 — Endpoint perigoso sem autenticação · CRITICAL

**Sinais:**
- Rota que executa SQL/código vindo do request (`execute(dados["sql"])`, `eval`).
- Rotas `/admin/*`, `reset`, `delete` em massa, relatórios financeiros, exclusão de usuários sem verificação de identidade/perfil.
- Rota que altera credencial ou identidade de uma conta (senha, e-mail, `role`, `active`) recebendo o id do alvo na URL/corpo, sem conferir que quem chama é o dono da conta ou admin. Basta um request anônimo para trocar a senha do admin e entrar como ele (account takeover).

**Recomendação:** remover execução arbitrária. **Proteger cada rota citada no finding**, com o nível de acesso da matriz do P-06 (admin / dono ou admin / autenticado). A proteção vale para a rota inteira, não para um campo: `PUT /users/<id>` exige dono ou admin mesmo quando o corpo só traz `name`. Campos de privilégio (`role`, `active`) exigem admin.

## AP-07 — Regra de negócio no lugar errado · HIGH

**Sinais:**
- Handler de rota com mais de ~30 linhas fazendo validação + consulta + cálculo + serialização.
- Cálculos de domínio (descontos, totais, status, atraso, taxas) dentro de rota ou de função de acesso a dados.
- Efeitos colaterais (notificação, e-mail, pagamento) disparados direto da rota.
- Camada `services/` existe mas não é usada pelas rotas.
- Efeito anunciado e não executado (comentário, log ou mensagem como "Devolver estoque", "estornar", `TODO`), ou operação inversa ausente: cancelamento/estorno que não desfaz o que a criação fez (estoque, saldo, vagas). Nomeie esse efeito como **ação própria** na *Recommendation* e como consequência própria no *Impact* (Playbook P-09b), para que a Fase 3 não o trate como simples mudança de camada.

## AP-08 — Estado global mutável / sem injeção de dependência · HIGH

**Sinais:**
- `global x` em Python; `let cache = {}` exportado em módulo JS; singletons de conexão criados na importação.
- Objetos instanciados dentro das funções que os usam (`NotificationService()` dentro da rota), impedindo substituição em testes.
- `check_same_thread=False` com conexão compartilhada.

## AP-09 — Operação multi-etapa sem transação / callback hell · HIGH

**Sinais:**
- Vários `INSERT`/`UPDATE` relacionados (pedido + itens + estoque; matrícula + pagamento) sem `BEGIN/COMMIT/ROLLBACK` ou `session` única com rollback.
- Callbacks aninhados 3+ níveis; resposta enviada em callbacks diferentes; contadores manuais de pendências.
- `DELETE` de um registro pai sem tratar as tabelas que o referenciam (`<pai>_id`), deixando órfãos — inclusive quando o banco não declara FK. Confira com `grep -n "<pai>_id"` no schema.

## AP-10 — Autenticação falsa ou ausente · HIGH

**Sinais:**
- Token fabricado (`'fake-jwt-token-' + id`), sem assinatura nem verificação.
- Login retorna dados do usuário mas nenhuma rota verifica credencial depois.
- Rotas que leem ou alteram dados de outros usuários sem credencial: listar todos os usuários/pedidos, ver pedidos de um usuário pelo id, mudar status de pedido, criar/editar/remover itens de catálogo, alterar senha/e-mail.

**Recomendação:** o login emite token assinado (HMAC com segredo de config / JWT) e um middleware o valida. **Toda rota citada no finding recebe proteção**, com o nível de acesso da matriz do P-06. Não existe recomendação parcial como "no mínimo as rotas administrativas" ou "as demais ficam como decisão de negócio". Proteger uma rota já é exceção de contrato prevista na regra 3 do SKILL.md. Só fica pública a rota que é anônima por natureza (login, cadastro de conta, health, leitura de catálogo público), e o relatório diz por quê.

**Como registrar (AP-06 e AP-10):** na *Recommendation*, liste cada rota com o seu nível, ex.: `GET /usuarios` → admin; `PUT /usuarios/<id>` → dono ou admin; `POST /pedidos` → autenticado (dono do `usuario_id`); `POST /login` → público. A Fase 3 transforma cada rota em uma ação verificável.

## AP-11 — Query N+1 · MEDIUM

**Sinais:**
- Query dentro de `for`/`forEach`/`map` iterando o resultado de outra query.
- `Model.query.get(x.fk)` ou acesso a relacionamento lazy dentro de loop.
- Uma query `COUNT` por valor de enum (status/prioridade) em vez de `GROUP BY`.

```bash
grep -rnE "^\s+(for |.*\.forEach\(|.*\.map\()" -A6 <arquivo> | grep -E "execute|query|\.get\(|\.all\(|\.run\("
```

## AP-12 — Tratamento de erro genérico e disperso · MEDIUM

**Sinais:**
- `except:` sem tipo; `except Exception as e: return {"erro": str(e)}` repetido em cada handler.
- Erros respondidos como texto solto e formatos diferentes entre rotas.
- Callbacks que ignoram `err`.
- Ausência de `@app.errorhandler` / middleware `(err, req, res, next)`.

## AP-13 — Validação de entrada ausente ou duplicada · MEDIUM

**Sinais:**
- Campos usados sem checagem de tipo/obrigatoriedade (`dados["preco"] < 0` quebra com string).
- Mesmas regras copiadas entre criar/atualizar, ou divergentes entre si.
- `request.get_json()` usado sem tratar `None`.

## AP-14 — Uso de API deprecated / obsoleta · MEDIUM

Verifique sempre. Tabela de referência (antigo → moderno):

| Stack | Deprecated / obsoleto | Equivalente moderno |
|---|---|---|
| Python ≥3.12 | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy 2.x | `Model.query.get(id)` / `session.query(M).get(id)` | `db.session.get(Model, id)` |
| SQLAlchemy 2.x | `Model.query.filter_by(...)` (estilo legado 1.x) | `db.session.execute(db.select(Model).filter_by(...)).scalars()` (aceitável manter `query` se o projeto todo usa; registrar como LOW/MEDIUM) |
| Flask ≥2.3 | `@app.before_first_request`, `flask.json.JSONEncoder` customizado | código no `create_app`, `app.json` provider |
| Flask | `app.run(debug=True)` fixo | `FLASK_DEBUG` via ambiente |
| Python | `type(x) == list` | `isinstance(x, list)` |
| Node | `new Buffer(...)` | `Buffer.from(...)` |
| Node | APIs de callback (`sqlite3`, `fs`) em código novo | Promises / `async`-`await` (`util.promisify`, `fs/promises`) |
| Node | `var`, `const self = this` | `const`/`let`, arrow functions |
| Node | `body-parser` separado (Express ≥4.16) | `express.json()` |
| Express 5 | `req.param()`, `res.send(status)` | `req.params`/`req.query`, `res.sendStatus()` |

```bash
grep -rnE "utcnow\(|\.query\.get\(|before_first_request|type\([a-z_]+\) ?==" --include=*.py .
grep -rnE "new Buffer\(|\bvar |self = this|require\('body-parser'\)" --include=*.js .
```

Se nada for encontrado, escreva no relatório: "Nenhuma API deprecated detectada".

## AP-15 — Lógica / serialização duplicada · MEDIUM

**Sinais:**
- O mesmo bloco (montar dict de entidade, calcular "atrasado", validar e-mail) em 2+ lugares.
- Método no model que faz a mesma coisa (`to_dict`, `is_overdue`) mas é ignorado pelas rotas.

## AP-16 — Magic numbers e strings soltas · LOW

**Sinais:** limites e faixas numéricas (`10000`, `0.1`, `200`, `4`), listas de status/roles/categorias literais repetidas, portas fixas. Constantes já definidas mas não usadas também contam.

## AP-17 — `print`/`console.log` como logging · LOW

**Sinais:** `print(` ou `console.log(` em código de aplicação para eventos/erros; notificações "simuladas" com print.

## AP-18 — Nomes ruins, imports mortos, estilo obsoleto · LOW

**Sinais:** variáveis de 1-3 letras sem significado (`u`, `e`, `p`, `cc`), campos de API abreviados, imports não usados (`import os, sys, json` sem uso), `if x: return True else: return False`.

```bash
# Python: imports não usados (aproximação)
for m in os sys json time math hashlib re; do grep -ln "^import.*\b$m\b\|^from $m " -r --include=*.py . ; done
```

---

## Regras de classificação

- Se um item se encaixa em duas severidades, use a **maior** e explique.
- Segurança que expõe dados ou permite execução/alteração arbitrária é sempre **CRITICAL**.
- Um mesmo trecho pode gerar findings distintos se as causas forem distintas (ex.: SQL concatenado = AP-01; o mesmo arquivo misturar domínios = AP-03).
- Mínimo esperado em projetos legados: ≥5 findings com ≥1 CRITICAL ou HIGH. Se encontrar menos, revise o catálogo inteiro de novo antes de concluir.
