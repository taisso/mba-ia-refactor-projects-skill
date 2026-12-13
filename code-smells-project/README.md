# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (senhas guardadas com hash).

## Configuração

Variáveis de ambiente documentadas em `.env.example`: `SECRET_KEY`, `ADMIN_TOKEN` (exigido no header `X-Admin-Token` em `/admin/*`), `SEED_ADMIN_PASSWORD`, `FLASK_DEBUG`, `HOST`, `PORT`, `DATABASE_PATH`, `APP_ENV`.

## Estrutura

`app.py` (entry point) → `src/app.py` (`create_app`) → `src/views` (rotas) → `src/controllers` (casos de uso) → `src/models` (SQL parametrizado), com `src/config`, `src/services` e `src/middlewares`.
