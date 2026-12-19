# Catálogo de Anti-patterns (Fase 2)

Cada entrada tem: **ID**, **severidade**, **sinais de detecção** (agnósticos + exemplos por stack), **não é finding quando**, e o **padrão do playbook** que corrige.

Escala de severidade:
- **CRITICAL** — falha grave de segurança ou arquitetura: expõe dados/credenciais, permite injeção, ou viola totalmente a separação de responsabilidades.
- **HIGH** — forte violação de MVC/SOLID que dificulta muito manutenção e testes.
- **MEDIUM** — padronização, duplicação, performance moderada, validação/erros mal tratados, APIs deprecated.
- **LOW** — legibilidade, nomes, magic numbers, logging improvisado, código morto.

> Os comandos `grep` são pontos de partida. **Sempre leia o trecho** para confirmar antes de registrar.
>
> Rode-os em **bash** a partir da raiz do projeto, depois de definir `EXCL` (diretórios ignorados), como em `project-analysis.md` §1:
> `EXCL="--exclude-dir=.git --exclude-dir=.claude --exclude-dir=.agents --exclude-dir=.codex --exclude-dir=.gemini --exclude-dir=.cursor --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=venv --exclude-dir=__pycache__ --exclude-dir=dist --exclude-dir=build"`
> Os globs de `--include` ficam sempre entre aspas (em zsh, `--include=*.py` sem aspas falha ou é expandido pelo shell).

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
| AP-10 | Autenticação falsa ou ausente em rotas que exigem identidade (sem tomada de conta nem vazamento de dado sensível) | HIGH | P-06 |
| AP-11 | Query N+1 | MEDIUM | P-07 |
| AP-12 | Tratamento de erro genérico/disperso, sem handler central; middlewares mal usados | MEDIUM | P-08 |
| AP-13 | Validação de entrada ausente ou duplicada | MEDIUM | P-15 |
| AP-14 | Uso de API deprecated / obsoleta | MEDIUM | P-12 |
| AP-15 | Lógica / serialização duplicada | MEDIUM | P-15 |
| AP-19 | Integração externa frágil (mensagem montada à mão, sem timeout, falha que derruba a requisição) | MEDIUM (HIGH se a falha derruba a requisição) | P-17 |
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
grep -rnE "execute\((f?\"|')[^\"']*(SELECT|INSERT|UPDATE|DELETE)[^\"']*(\"|')\s*\+|execute\(f\"|\.format\(" $EXCL --include='*.py' .
grep -rnE "\.(run|get|all|query|exec)\(\s*(\`[^\`]*\\\$\{|['\"][^'\"]*['\"]\s*\+)" $EXCL --include='*.js' --include='*.ts' .
```

**Não é finding quando:** a query usa placeholders (`?`, `%s`, `:nome`, `$1`) e os valores vão em tupla/array separado; ou quando é ORM sem SQL cru.

**Impacto:** leitura/alteração/remoção arbitrária do banco; bypass de login.

## AP-02 — Credenciais / segredos hardcoded · CRITICAL

**Sinais:**
- Literais atribuídos a `SECRET_KEY`, `password`, `pass`, `pwd`, `token`, `api_key`, `apiKey`, `*_KEY`, `smtp*`, `dbPass`, chaves com prefixo `pk_live`, `sk_live`.
- `DEBUG = True`, `app.run(debug=True)` fixos no código (debug expõe console interativo). Registre **só aqui** (não repita como AP-14).
- Seed (script separado ou embutido no boot) que cria contas com senha literal (`('admin@...', '1234', 'admin')`, `INSERT ... VALUES (..., 'admin123')`). Vale para **qualquer** conta, inclusive de exemplo: quem roda o seed em outro ambiente cria um admin com senha pública. Liste o arquivo e as linhas do seed no mesmo finding dos demais segredos.

```bash
grep -rniE "(secret|passw|pwd|pass|token|api_?key|gateway|smtp)[a-z_]*['\"]?\s*[:=]\s*['\"][^'\"]{3,}" $EXCL --include='*.py' --include='*.js' --include='*.ts' .
grep -rnE "debug\s*=\s*True|DEBUG['\"]?\]?\s*=\s*True" $EXCL --include='*.py' .
# seeds: senha literal ao criar conta
grep -rniE "(set_password|hash|senha|password|pwd)[^=]*\(?\s*['\"][^'\"]{3,}['\"]|['\"][^'\"]+@[^'\"]+['\"]\s*,\s*['\"][^'\"]{3,}['\"]" $EXCL --include='*seed*' --include='*database*' --include='*schema*' .
# seed por SQL embutido no boot (qualquer arquivo-fonte)
grep -rniE "INSERT INTO [a-z_]*(user|usuario|account|conta|member|membro|cliente)[a-z_]*[^;]*VALUES[^;]*'[^']{3,}'" $EXCL --include='*.py' --include='*.js' --include='*.ts' --include='*.sql' .
```

**Não é finding quando:** o valor vem de `os.environ`/`process.env`/arquivo de config fora do VCS e o default é vazio ou gerado em runtime.

## AP-03 — God Class / God Module · CRITICAL

**Sinais:**
- Uma classe/arquivo que acumula **3+** destas responsabilidades: conexão/schema do banco, seed, registro de rotas, validação de request, regra de negócio, serialização, integração externa.
- Arquivo com funções de vários domínios (produtos + usuários + pedidos + relatórios) sem separação.
- Classes/arquivos chamados `*Manager`, `Utils`, `Helper`, `Main` com centenas de linhas.

**Como medir:** liste as responsabilidades encontradas no arquivo e os domínios atendidos; cite o intervalo de linhas (`arquivo:1-N`).

**Não é finding quando:** o arquivo é um composition root que só instancia e conecta camadas.

## AP-04 — Armazenamento inseguro de senha · CRITICAL

**Sinais:**
- Senha gravada/comparada como texto: `WHERE senha = '...'`, `INSERT ... senha` com o valor recebido.
- `hashlib.md5`, `hashlib.sha1`, `sha256` sem salt/iterações; `crypto.createHash('md5'|'sha1')`.
- Funções caseiras: base64, loops de concatenação, "badCrypto".

```bash
grep -rnE "md5|sha1\(|createHash\(|base64|b64encode" $EXCL --include='*.py' --include='*.js' --include='*.ts' .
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

**Recomendação:** remover execução arbitrária. **Proteger cada rota citada no finding**, com o nível da [Matriz de acesso](#matriz-de-acesso-ap-06-e-ap-10).

## AP-07 — Regra de negócio no lugar errado · HIGH

**Sinais:**
- Handler de rota com mais de ~30 linhas fazendo validação + consulta + cálculo + serialização.
- Cálculos de domínio (descontos, totais, status, atraso, taxas) dentro de rota ou de função de acesso a dados.
- Efeitos colaterais (notificação, e-mail, pagamento) disparados direto da rota.
- Camada `services/` existe mas não é usada pelas rotas.
- Efeito anunciado e não executado (comentário, log ou mensagem como "devolver ...", "estornar", `TODO`), ou operação inversa ausente: cancelamento/estorno que não desfaz o que a criação fez (quantidade reservada, saldo, vagas). Nomeie esse efeito como **ação própria** na *Recommendation* e como consequência própria no *Impact* (Playbook P-09b), para que a Fase 3 não o trate como simples mudança de camada.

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
- Token previsível ou fabricado (prefixo fixo + id, id em base64, timestamp), sem assinatura nem verificação.
- Login retorna dados do usuário mas nenhuma rota verifica credencial depois.
- Rotas que leem ou alteram dados de outros usuários sem credencial: listagens globais, dados de um usuário pelo id, mudança de status, CRUD de catálogo.

**Fronteira com AP-06:** se a rota sem credencial permite **tomar uma conta** (trocar senha/e-mail/`role` de outro) ou **devolve dado sensível** (senha, hash, segredo, dados de pagamento), registre-a no AP-06 (CRITICAL). O AP-10 (HIGH) cobre a autenticação inexistente/falsa e as demais rotas sem identidade. Uma rota entra em um só dos dois findings.

**Recomendação:** o login emite token assinado (HMAC com segredo de config / JWT) e um middleware o valida. **Toda rota citada no finding recebe proteção**, com o nível da [Matriz de acesso](#matriz-de-acesso-ap-06-e-ap-10). Não existe recomendação parcial como "no mínimo as rotas administrativas".

## Matriz de acesso (AP-06 e AP-10)

Usada na Fase 2 para escrever a *Recommendation* e na Fase 3 como checklist (uma ação por rota; implementação no Playbook P-06). Dê a **cada rota citada no finding** um nível:

| Nível | Quando usar | Exemplos genéricos |
|---|---|---|
| público | Anônima por natureza | `POST /login`, cadastro de conta, `GET /health`, leitura de catálogo público |
| autenticado | Ação do próprio usuário. Se o corpo traz o id do dono (`<dono>_id`), ele precisa ser o do token (ou o chamador é admin) | `POST /<recursos-do-usuario>` |
| dono ou admin | Rota com `<id>` de uma conta ou de dados de uma conta | `GET/PUT/DELETE /<contas>/<id>` (inclui **troca de senha e e-mail**), `GET /<recursos>/<conta>/<id>` |
| admin | Dados de todos, catálogo, status, papéis, relatórios, reset | listagens globais, mudança de status, CRUD de catálogo, `/relatorios/*`, `/admin/*` |

Regras:
1. A proteção vale para a **rota inteira**, não para um campo: `PUT /<contas>/<id>` exige dono ou admin mesmo quando o corpo só traz `name`.
2. Dentro de uma rota "dono ou admin", campos de privilégio (`role`, `active`) continuam exigindo admin.
3. Rota citada no finding fica protegida. "Proteger só `/admin/*` e deixar o resto como decisão de negócio" não resolve o finding. Proteger rota é exceção de contrato prevista (regra 3 do SKILL.md).
4. Só fica pública a rota anônima por natureza, e o relatório diz por quê.

**Como registrar:** na *Recommendation*, liste cada rota com o seu nível, ex.: `GET /<contas>` → admin; `PUT /<contas>/<id>` → dono ou admin; `POST /<pedidos>` → autenticado (dono do `<conta>_id`); `POST /login` → público.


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
- Middlewares mal usados: error handler registrado **antes** das rotas (Express) e por isso nunca acionado; middleware que responde sem chamar `next()` ou chama `next()` depois de responder; autenticação/CORS/parsing repetidos em cada handler em vez de registrados uma vez; middleware global fazendo trabalho de uma rota só.

**Não é finding quando:** o `except Exception` (ou `catch` sem filtro) fica na **fronteira de um service de integração** (e-mail, webhook, gateway chamado depois do commit), registra a falha com `logger.exception`/`logger.error` e devolve um resultado explícito. Esse é o padrão P-17; estreitar esse `except` deixa escapar erros de codificação, TLS ou protocolo para a requisição.

## AP-13 — Validação de entrada ausente ou duplicada · MEDIUM

**Sinais:**
- Campos usados sem checagem de tipo/obrigatoriedade (`dados["preco"] < 0` quebra com string).
- Mesmas regras copiadas entre criar/atualizar, ou divergentes entre si.
- `request.get_json()` usado sem tratar `None`.

## AP-14 — Uso de API deprecated / obsoleta · MEDIUM

Verifique sempre. Só entra aqui API marcada como deprecated/removida pela linguagem, framework ou biblioteca (com o equivalente moderno). Estilo antigo que continua suportado (`var`, `const self = this`, `type(x) == list`) é AP-18; `debug=True` fixo é AP-02. Tabela de referência (antigo → moderno):

| Stack | Deprecated / obsoleto | Equivalente moderno |
|---|---|---|
| Python ≥3.12 | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy 2.x | `Model.query.get(id)` / `session.query(M).get(id)` | `db.session.get(Model, id)` |
| SQLAlchemy 2.x | `Model.query.filter_by(...)` (estilo legado 1.x) | `db.session.execute(db.select(Model).filter_by(...)).scalars()` (aceitável manter `query` se o projeto todo usa; registrar como LOW/MEDIUM) |
| Flask ≥2.3 | `@app.before_first_request`, `flask.json.JSONEncoder` customizado | código no `create_app`, `app.json` provider |
| Node | `new Buffer(...)` | `Buffer.from(...)` |
| Node | APIs de callback (`sqlite3`, `fs`) em código novo | Promises / `async`-`await` (`util.promisify`, `fs/promises`) |
| Node | `body-parser` separado (Express ≥4.16) | `express.json()` |
| Express 5 | `req.param()`, `res.send(status)` | `req.params`/`req.query`, `res.sendStatus()` |

```bash
grep -rnE "utcnow\(|utcfromtimestamp\(|\.query\.get(_or_404)?\(|before_first_request|JSONEncoder" $EXCL --include='*.py' .
grep -rnE "new Buffer\(|require\('body-parser'\)|req\.param\(" $EXCL --include='*.js' --include='*.ts' .
```

Se nada for encontrado, escreva no relatório: "Nenhuma API deprecated detectada".

## AP-15 — Lógica / serialização duplicada · MEDIUM

**Sinais:**
- O mesmo bloco (montar dict de entidade, calcular "atrasado", validar e-mail) em 2+ lugares.
- Método no model que faz a mesma coisa (`to_dict`, `is_overdue`) mas é ignorado pelas rotas.

## AP-19 — Integração externa frágil · MEDIUM (HIGH se a falha derruba a requisição)

Integração = qualquer chamada de rede para fora da app: e-mail (SMTP), webhook, gateway de pagamento, API HTTP de terceiros, fila. Registre cada uma no inventário de integrações da Fase 1 (`project-analysis.md` §6b), **mesmo que hoje ela nunca seja chamada**: se a Fase 3 for ligá-la a uma rota, ela precisa estar correta.

**Sinais:**
- Mensagem de protocolo montada à mão por string: `f"Subject: {s}\n\n{b}"` passado a `smtplib.sendmail`, cabeçalhos concatenados, JSON por concatenação (`'{"x":' + v + '}'`). Em Python, `sendmail` com `str` só aceita ASCII: assunto ou corpo com acento (`"Notificação"`, `"Olá"`) lança `UnicodeEncodeError` e o e-mail nunca sai. Faltam também `From`/`To`/`Date`, e um `\n` vindo do usuário injeta cabeçalhos.
- Chamada de rede sem timeout: `smtplib.SMTP(host, port)` sem `timeout=`, `requests.post(url)` sem `timeout`, `fetch(url)` sem `signal`.
- Efeito colateral (notificação, webhook) chamado **depois do commit** sem isolar a falha: a exceção sobe para a rota e o cliente recebe 5xx com a operação já gravada (e, se repetir o request, duplica o registro). Um `except` estreito na integração (ex.: só `SMTPException`/`OSError`) tem o mesmo efeito, porque `UnicodeEncodeError`/`ValueError` passam.
- Falha engolida sem rastro (`except Exception: pass`, `print`), remetente vazio ou fixo, host/credenciais fixos (os segredos também são AP-02).

```bash
grep -rnE "smtplib|sendmail\(|send_message\(|nodemailer|requests\.(get|post|put|patch|delete)\(|httpx\.|urlopen\(|fetch\(|axios|https?\.request\(" $EXCL --include='*.py' --include='*.js' --include='*.ts' .
grep -rnE "Subject: |\\\\n\\\\n" $EXCL --include='*.py' --include='*.js' --include='*.ts' .
```

**Severidade:** MEDIUM. Passa a **HIGH** quando a falha da integração devolve erro ao cliente depois de a operação principal ter sido gravada, ou quando a integração é a própria operação (cobrança) e a falha deixa dados inconsistentes. Escreva o *Impact* como cenário observável: "com SMTP configurado, `POST /<recurso>` com `<dono>_id` grava o registro, o envio lança `UnicodeEncodeError` e a resposta é 500".

**Não é finding quando:** a integração é simulada (só registra em log, sem rede); ou já segue o P-17 (mensagem pela API do formato, timeout, falha capturada na fronteira com log e resultado explícito).

**Recomendação:** Playbook P-17. Na Fase 3 ela é validada com o destino **configurado** apontando para um fake local (SKILL.md §3.4.6), não só no modo "não configurado".

## AP-16 — Magic numbers e strings soltas · LOW

**Sinais:** limites e faixas numéricas (`10000`, `0.1`, `200`, `4`), listas de status/roles/categorias literais repetidas, portas fixas. Constantes já definidas mas não usadas também contam.

## AP-17 — `print`/`console.log` como logging · LOW

**Sinais:** `print(` ou `console.log(` em código de aplicação para eventos/erros; notificações "simuladas" com print.

## AP-18 — Nomes ruins, imports mortos, estilo obsoleto · LOW

**Sinais:** variáveis de 1-3 letras sem significado (`u`, `e`, `p`, `cc`), campos de API abreviados, imports não usados (`import os, sys, json` sem uso), `if x: return True else: return False`. Estilo obsoleto ainda suportado: `var`, `const self = this`, `type(x) == list` (→ `const`/`let`, arrow functions, `isinstance`).

```bash
# Python: imports não usados (aproximação)
for m in os sys json time math hashlib re; do grep -ln "^import.*\b$m\b\|^from $m " -r $EXCL --include='*.py' . ; done
```

---

## Regras de classificação

- Se um item se encaixa em duas severidades, use a **maior** e explique.
- Segurança que expõe dados sensíveis, permite tomada de conta ou execução/alteração arbitrária é sempre **CRITICAL** (AP-01 a AP-06). A ausência/falsificação de autenticação sem esses efeitos é **HIGH** (AP-10) — veja a fronteira AP-06/AP-10.
- Um mesmo trecho pode gerar findings distintos se as causas forem distintas (ex.: SQL concatenado = AP-01; o mesmo arquivo misturar domínios = AP-03).
- Mínimo esperado em projetos legados: ≥5 findings com ≥1 CRITICAL ou HIGH. Se encontrar menos, revise o catálogo inteiro de novo antes de concluir.
