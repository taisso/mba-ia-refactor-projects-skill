# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Configuração via variáveis de ambiente (veja `.env.example`). As rotas administrativas
(`GET /api/admin/financial-report`, `DELETE /api/users/:id`) exigem o header `X-Admin-Token`
com o valor de `ADMIN_TOKEN`; sem `ADMIN_TOKEN` definido elas respondem 401.

Exemplos de requisições estão em `api.http`.
