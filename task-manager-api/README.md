# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para MVC (relatório: `../reports/audit-project-3.md`).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: SECRET_KEY, ADMIN_TOKEN, SMTP_*
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000` (`HOST`/`PORT` via ambiente). O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo.

## Estrutura

```
app.py            composition root (create_app) + start
config/           settings (ambiente) e constantes de domínio
models/           entidades SQLAlchemy, consultas e serialização
controllers/      casos de uso e validação
routes/           blueprints (binding HTTP → controller)
services/         token assinado, notificação por e-mail
middlewares/      error handler central e autorização admin
```

## Autenticação

`POST /login` devolve um `token` assinado. Rotas administrativas (`DELETE /users/<id>`, `DELETE /categories/<id>`, e criar/alterar `role`/`active` de usuários) exigem `Authorization: Bearer <token>` de um usuário `admin` ou o header `X-Admin-Token` igual a `ADMIN_TOKEN`.
