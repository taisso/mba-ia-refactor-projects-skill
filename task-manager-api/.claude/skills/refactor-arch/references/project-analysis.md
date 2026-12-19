# Análise de Projeto — Heurísticas (Fase 1)

Objetivo: descobrir **o que** é o projeto (linguagem, framework, banco, domínio) e **como** ele está organizado hoje, sem assumir nada. Toda conclusão deve vir de uma evidência concreta (arquivo + trecho).

## 1. Inventário de arquivos

Todos os comandos desta skill são escritos para **bash** (se o shell for zsh/fish, rode via `bash -c '...'`). Defina uma vez os diretórios ignorados e use `$EXCL` em todo `grep -r`; deixe os globs de `--include` entre aspas:

```bash
EXCL="--exclude-dir=.git --exclude-dir=.claude --exclude-dir=.agents --exclude-dir=.codex --exclude-dir=.gemini --exclude-dir=.cursor --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=venv --exclude-dir=__pycache__ --exclude-dir=dist --exclude-dir=build"

# Arquivos-fonte (ajuste as extensões ao que existir)
find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' -o -name '*.mjs' -o -name '*.cjs' \
  -o -name '*.go' -o -name '*.java' -o -name '*.rb' -o -name '*.php' -o -name '*.cs' \) \
  -not -path './.claude/*' -not -path './.agents/*' -not -path './.codex/*' -not -path './.gemini/*' -not -path './.cursor/*' -not -path './.git/*' -not -path '*/node_modules/*' \
  -not -path '*/.venv/*' -not -path '*/venv/*' -not -path '*/__pycache__/*' \
  -not -path '*/dist/*' -not -path '*/build/*' | sort

# Linhas por arquivo (mesmo find, terminando em)
... | sort | xargs wc -l
```

- Conte apenas código-fonte da aplicação. Não conte lockfiles, `.http`, `README`, dependências instaladas nem a própria skill (nem outras configurações de agente).
- Arquivos `__init__.py` vazios contam como arquivos, mas não acrescentam LOC relevantes.

## 2. Linguagem e versão

| Evidência | Conclusão |
|---|---|
| `requirements.txt`, `pyproject.toml`, `setup.py`, `Pipfile`, maioria `.py` | Python (versão: `python_requires`, `.python-version`, `pyproject`, ou "3.x" se não declarado) |
| `package.json` + `.js`/`.mjs` | JavaScript (Node). `engines.node` dá a versão |
| `package.json` + `tsconfig.json` / `.ts` | TypeScript |
| `go.mod` | Go |
| `pom.xml` / `build.gradle` | Java/Kotlin |
| `Gemfile` | Ruby |
| `composer.json` | PHP |
| `*.csproj` | C# |

## 3. Framework

Procure no manifesto **e** confirme nos imports/uso:

| Stack | Manifesto | Sinal no código |
|---|---|---|
| Flask | `flask==X` | `from flask import Flask`, `@app.route`, `Blueprint`, `app.add_url_rule` |
| FastAPI | `fastapi` | `FastAPI()`, `@app.get`, `APIRouter` |
| Django | `django` | `urls.py`, `views.py`, `settings.py`, `INSTALLED_APPS` |
| Express | `"express"` | `require('express')`, `app.get(`, `express.Router()` |
| NestJS | `@nestjs/core` | `@Controller`, `@Module` |
| Koa / Fastify / Hapi | `koa` / `fastify` / `@hapi/hapi` | `new Koa()`, `fastify()` |
| Spring | `spring-boot-starter-web` | `@RestController` |
| Gin / Echo | `gin-gonic/gin` / `labstack/echo` | `gin.Default()`, `e.GET` |

Registre a versão **declarada** no manifesto (ex.: `Flask 3.1.1`, `Express ^4.18.2`). Liste extensões relevantes (`flask-cors`, `flask-sqlalchemy`, `marshmallow`, `sqlite3`, `mongoose`...).

## 4. Banco de dados e acesso a dados

| Sinal | Engine / Estilo |
|---|---|
| `import sqlite3`, `sqlite3.connect(` | SQLite, SQL cru (driver) |
| `require('sqlite3')`, `new sqlite3.Database(` | SQLite, SQL cru, API de callbacks |
| `':memory:'` | Banco em memória — dados somem a cada boot |
| `SQLALCHEMY_DATABASE_URI`, `db.Model`, `Model.query` | ORM SQLAlchemy (Flask-SQLAlchemy) |
| `psycopg2`, `pg`, `mysql`, `mysql2` | Postgres / MySQL, SQL cru |
| `mongoose`, `pymongo` | MongoDB |
| `prisma`, `sequelize`, `typeorm`, `knex` | ORM / query builder Node |

Mapeie as **tabelas/entidades**: `CREATE TABLE <nome>`, `__tablename__ = '<nome>'`, `class X(db.Model)`, schemas do ORM. Note se há seed embutido no boot (`INSERT` em função de inicialização) ou script separado (`seed.py`, `seed.js`).

## 5. Entry point e comando de start

- Python: arquivo com `if __name__ == '__main__':` + `app.run(...)`, ou `create_app()`; comando `python app.py` / `flask run`.
- Node: `package.json` → `scripts.start` / `main`; arquivo com `app.listen(`.
- Registre a **porta** (`port=5000`, `config.port`, `PORT`).

## 6. Inventário de endpoints

Use o padrão do framework detectado e registre `MÉTODO caminho → arquivo:linha (handler)`:

| Framework | Comando |
|---|---|
| Flask | `grep -rnE "@[a-zA-Z_]+\.(route|get|post|put|patch|delete)\(|add_url_rule\(" $EXCL --include='*.py' .` |
| FastAPI | `grep -rnE "@[a-zA-Z_]+\.(get|post|put|patch|delete)\(" $EXCL --include='*.py' .` |
| Express | `grep -rnE "\.(get|post|put|patch|delete|all|route)\(\s*['\"\`]/" $EXCL --include='*.js' --include='*.ts' .` |
| Django | `grep -rn "path(" $EXCL --include='urls.py' .` |

Confira a contagem: nenhum resultado pode vir de dependências instaladas. Se vier, o `$EXCL` não foi aplicado.

Inclua prefixos de `Blueprint(url_prefix=...)` / `app.use('/prefix', router)`. Arquivos `.http`, coleções Postman ou o README podem trazer exemplos de payload — use-os na validação.

## 6b. Inventário de integrações externas

Toda chamada de rede para fora da app: e-mail (SMTP), webhook, gateway de pagamento, API HTTP de terceiros, fila. Registre `tipo → arquivo:linha → configuração (host/porta/credenciais, de onde vêm) → gatilho (rota que dispara, ou "nunca chamada")`.

```bash
grep -rnE "smtplib|nodemailer|requests\.|httpx|urllib\.request|urlopen\(|fetch\(|axios|https?\.request\(|boto3|stripe|twilio|pika|amqp|kafka" $EXCL --include='*.py' --include='*.js' --include='*.ts' .
```

- Integração **simulada** (só `print`/log, sem rede) também entra, marcada como `simulada`: a Fase 3 não precisa de fake para ela.
- Integração que existe mas **nunca é chamada** entra com gatilho "nunca chamada". Se a refatoração for ligá-la a uma rota, a Fase 3 a valida com o destino configurado (SKILL.md §3.4.6).
- Sem integrações: escreva `none`.

## 7. Domínio da aplicação

Infira pelo vocabulário de tabelas, rotas e models. Descreva em uma linha: **tipo de aplicação + entidades principais**, usando os nomes que aparecem no código. Exemplos de formato:
- `books`, `loans`, `members`, `/returns` → "Biblioteca (livros, empréstimos, membros)".
- `pacientes`, `consultas`, `medicos`, `/agenda` → "Agendamento clínico (pacientes, consultas, médicos)".
- `posts`, `comments`, `authors` → "Blog API (posts, comentários, autores)".

## 8. Classificação da arquitetura atual

| Classificação | Sinais |
|---|---|
| **Monolito sem camadas** | 1 a poucos arquivos fazem tudo; rotas, SQL e regras misturados; "manager"/"utils" gigantes. |
| **Camadas nominais** | Pastas como `models/`, `controllers/`, `routes/` existem, mas os nomes não batem com o conteúdo (ex.: `models.py` com regra de negócio; rotas com queries e validação; `services/` sem uso). |
| **Parcialmente em camadas** | Models ORM e rotas separados, porém rotas concentram regra de negócio/serialização; sem controllers, sem config, sem error handler central. |
| **Em camadas (MVC)** | Rotas finas → controllers → models; config isolada; erros centralizados. |

Justifique com 1 evidência (ex.: "`<Arquivo>.js` cria schema, faz seed e registra rotas").

## 9. Checklist de saída da Fase 1

- [ ] Linguagem e framework com versão do manifesto
- [ ] Banco + estilo de acesso + tabelas
- [ ] Domínio em uma linha
- [ ] Classificação da arquitetura com evidência
- [ ] Número de arquivos e LOC conferidos com `wc -l` (e quantos foram lidos por completo, se houve amostragem)
- [ ] Inventário completo de endpoints com arquivo:linha
- [ ] Inventário de integrações externas (tipo, arquivo:linha, config, gatilho) ou `none`
- [ ] Comando de start e porta
