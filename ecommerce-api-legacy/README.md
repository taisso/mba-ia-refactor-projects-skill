# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC pela skill `refactor-arch`.

## Como rodar

```bash
npm install
cp .env.example .env   # opcional: preencha e exporte as variáveis
ADMIN_TOKEN=<token> SEED_USER_PASSWORD=<senha> npm start
```

A aplicação sobe em `http://localhost:3000` (`PORT`). O banco SQLite é em memória (`DB_PATH`) e recebe o seed no boot; a senha do usuário de seed vem de `SEED_USER_PASSWORD` e é gravada com hash (scrypt).

Sem `ADMIN_TOKEN` ou `SEED_USER_PASSWORD`, a aplicação gera valores aleatórios temporários e avisa no log.

## Autenticação

| Rota | Acesso |
|---|---|
| `POST /api/checkout` | público; se o e-mail já tem conta, `pwd` precisa ser a senha dela (401 caso contrário) |
| `GET /api/admin/financial-report` | admin: `Authorization: Bearer <ADMIN_TOKEN>` |
| `DELETE /api/users/:id` | admin: `Authorization: Bearer <ADMIN_TOKEN>` |

## Estrutura

`src/app.js` (entry) → `src/server.js` (`createApp`) → `routes/` → `controllers/` → `models/` / `services/`, com `config/`, `database/` e `middlewares/` (auth, error handler).

Exemplos de requisições estão em `api.http`.
