# code-smells-project

API de E-commerce em Python/Flask (produtos, usuários, pedidos, relatório de vendas), refatorada para MVC pela skill `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # preencha SECRET_KEY e as senhas de seed; exporte as variáveis no shell
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (`HOST`/`PORT` configuráveis). O banco SQLite (`DATABASE_PATH`, padrão `loja.db`) é criado no primeiro boot com produtos e três usuários de exemplo (`admin@loja.com`, `joao@email.com`, `maria@email.com`). As senhas deles vêm de `SEED_ADMIN_PASSWORD`, `SEED_JOAO_PASSWORD`, `SEED_MARIA_PASSWORD`; se ausentes, são aleatórias. Senhas são guardadas com hash scrypt; bancos antigos com senha em texto puro são migrados no boot.

## Estrutura

```
app.py                 # entry point (python app.py)
src/app.py             # create_app(): composition root
src/config/            # settings (ambiente) e constantes de domínio
src/database.py        # conexão por request, transações, schema, seed
src/models/            # acesso a dados (SQL parametrizado)
src/controllers/       # casos de uso, regras e validação
src/views/             # Blueprints (rotas HTTP)
src/services/          # senha, token, notificação
src/middlewares/       # auth e error handler
```

## Autenticação

`POST /login` devolve, além de `dados`, o campo `token`. Envie-o como `Authorization: Bearer <token>`. Opcionalmente, `X-Admin-Token: <ADMIN_TOKEN>` dá acesso administrativo.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Autenticado (dono do `usuario_id` ou admin) | `POST /pedidos` |
| Dono ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>` |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` |

Sem credencial → 401; credencial sem permissão → 403.

## Mudanças de contrato em relação à versão legada

- `POST /admin/query` (SQL arbitrário) foi removido.
- Rotas da tabela acima exigem credencial; `POST /login` acrescenta `token`.
- `senha` não aparece mais em `GET /usuarios` e `GET /usuarios/<id>`; `GET /health` não devolve mais `secret_key`, `db_path` e `debug`.
- Erros têm sempre o formato `{"erro": "...", "sucesso": false}`; erros internos não expõem a mensagem da exceção.
- Validação mais estrita: tipos numéricos em produtos, `quantidade` inteira > 0 nos itens, e-mail válido e único (409), mesmas regras em criar e atualizar produto.
- `PUT /pedidos/<id>/status` em pedido inexistente → 404; cancelar devolve o estoque (reativar baixa de novo).
- `DELETE /produtos/<id>` de produto já vendido faz exclusão lógica (some do catálogo, histórico preservado).
