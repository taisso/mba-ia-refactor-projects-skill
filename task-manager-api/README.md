# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC: `routes/` (views HTTP) → `controllers/` (casos de uso e validação) → `models/` (SQLAlchemy), com `services/` (senha, token, e-mail), `middlewares/` (erros e autenticação) e `config/` (ambiente e constantes). O composition root é `create_app()` em `app.py`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # preencha SECRET_KEY e, se quiser, SMTP_* e SEED_*
python seed.py              # sem SEED_*_PASSWORD, as senhas são geradas e exibidas uma vez
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (`HOST`/`PORT` configuráveis). Debug fica desligado por padrão (`FLASK_DEBUG=1` para ligar em desenvolvimento).

## Autenticação

`POST /login` devolve `token`. Envie-o em `Authorization: Bearer <token>`.

| Nível | Rotas |
|---|---|
| público | `POST /login`, `POST /users` (só `role: user`; outros papéis exigem admin), `GET /health`, `GET /` |
| autenticado | `POST /tasks` (dono do `user_id`), `GET /categories` |
| dono ou admin | `GET/PUT/DELETE /tasks/<id>`, `GET/PUT/DELETE /users/<id>` (`role`/`active` só admin), `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| admin | `GET /tasks`, `GET /tasks/search`, `GET /tasks/stats`, `GET /users`, `GET /reports/summary`, `POST/PUT/DELETE /categories` |

Sem credencial: `401`; credencial sem permissão: `403`. Erros sempre no formato `{"error": "<mensagem>"}`.

## E-mail

Ao criar ou reatribuir uma task com `user_id`, o usuário atribuído recebe um e-mail se `SMTP_HOST` estiver definido; sem ele, o envio é pulado e registrado no log. Falhas de envio são registradas e não afetam a resposta.
