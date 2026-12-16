# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, refatorada para MVC (rotas finas → controllers → models, com config, services e middlewares).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env          # defina SECRET_KEY e, se quiser, as senhas do seed
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (ajuste com `HOST`/`PORT`). O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo. As senhas dos usuários de exemplo vêm de `SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD` e `SEED_MANAGER_PASSWORD`; sem elas, o seed gera senhas aleatórias e as mostra no terminal.

## Configuração

Todas as variáveis estão documentadas em `.env.example`. Sem `SECRET_KEY` a app gera uma chave aleatória a cada boot (os tokens deixam de valer após restart). O modo debug fica desligado, a menos que `FLASK_DEBUG=1`. Sem `SMTP_HOST`, as notificações de atribuição de task são só registradas em log.

## Autenticação

`POST /login` devolve `message`, `user` e `token`. Envie o token nas demais rotas:

```
Authorization: Bearer <token>
```

| Nível | Rotas |
|---|---|
| público | `GET /`, `GET /health`, `POST /login`, `POST /users` (só `role` `user`; outros roles exigem admin) |
| autenticado | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats`, `POST /tasks` (não-admin só atribui a si mesmo), `GET /categories` |
| dono da task ou admin | `PUT /tasks/<id>`, `DELETE /tasks/<id>` |
| dono ou admin | `GET /users/<id>`, `PUT /users/<id>` (`role`/`active` só admin), `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| admin | `GET /users`, `DELETE /users/<id>`, `GET /reports/summary`, `POST/PUT/DELETE /categories` |

Sem token válido a resposta é `401`; com token sem permissão, `403`. Erros sempre no formato `{"error": "..."}`.

## Estrutura

```
app.py            composition root (create_app) + start
config/           settings (ambiente) e constantes de domínio
models/           entidades SQLAlchemy, serialização e consultas
controllers/      casos de uso e validação
routes/           Blueprints (binding HTTP)
services/         senha, token, notificação
middlewares/      autenticação e error handler
errors.py         exceções de domínio
```
