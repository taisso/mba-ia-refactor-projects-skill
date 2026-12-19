# Guidelines de Arquitetura MVC (Fase 3)

Arquitetura-alvo para APIs backend. Em uma API sem HTML, a **View** é a camada de apresentação HTTP: definição de rotas + formatação da resposta (JSON). O fluxo é sempre:

```
HTTP request → View/Route → Controller → Model (dados) → Controller → View/Route → HTTP response
                    ↑                ↘ Service (integrações, hashing, notificação)
              Middlewares (erro, auth)        Config (lido por todos, não importa ninguém)
```

## Responsabilidades por camada

| Camada | Faz | Não faz |
|---|---|---|
| **Config** (`config/`) | Lê variáveis de ambiente, define defaults seguros, constantes de domínio (status válidos, limites). | Acessar banco, importar outras camadas. |
| **Models** (`models/`) | Representa entidades e persiste/consulta dados: schema, queries **parametrizadas**, joins, transações de baixo nível, serialização segura da entidade (`to_dict` sem campos sensíveis). | Ler `request`, montar resposta HTTP, regras de negócio de fluxo (descontos, notificações). |
| **Controllers** (`controllers/`) | Concentra o fluxo do caso de uso: valida a entrada, aplica regras de negócio, orquestra models e services, decide sucesso/erro (lançando exceções de domínio). Recebe dados já extraídos (dict/objeto), não o objeto `request` do framework. | Saber de rotas/URLs, SQL cru, formatar status HTTP diretamente (prefira exceções tipadas). |
| **Views / Routes** (`views/` ou `routes/`) | Declara rotas, extrai parâmetros/body, chama o controller, devolve a resposta com o status e o envelope JSON do contrato. | Regra de negócio, queries, `try/except` genérico. |
| **Services** (`services/`, opcional) | Integrações e utilidades de infraestrutura: e-mail, pagamento, hashing de senha, tokens, logging estruturado. Integração externa monta a mensagem pela API do formato, tem timeout e, quando é efeito colateral, captura a própria falha e a registra (P-17). | Lógica de rota; depender de controllers; deixar falha de envio (e-mail, webhook) virar erro da requisição. |
| **Middlewares** (`middlewares/`) | Error handler centralizado (mapeia exceções → status/JSON), autenticação/autorização, CORS. | Regra de negócio. |
| **Composition root** (`app.py` / `app.js`) | Cria a app, carrega config, inicializa banco, registra rotas e middlewares. | Definir handlers ou regras. |

## Regras de dependência

1. Routes → Controllers → Models/Services. Nunca o contrário.
2. Config pode ser importada por qualquer camada e não importa nenhuma.
3. Models não importam controllers, routes nem objetos do framework web.
4. Controllers não conhecem `request`/`res` do framework (facilita testes).
5. Dependências compartilhadas (conexão, serviços) são criadas no composition root e injetadas/obtidas via função de fábrica — nada de estado global mutável espalhado.
6. Erros de domínio são exceções/classes próprias (`NotFoundError`, `ValidationError`, `ConflictError`, `UnauthorizedError`) tratadas **em um só lugar**.

## Estrutura-alvo — Python (Flask)

```
<projeto>/
├── app.py                      # shim: from src.app import create_app; app = create_app(); app.run(...)
├── requirements.txt
├── .env.example
└── src/
    ├── __init__.py
    ├── app.py                  # create_app(): composition root
    ├── config/
    │   ├── settings.py         # Settings via os.environ
    │   └── constants.py        # constantes de domínio (status, limites) — P-13
    ├── database.py             # conexão/sessão por request, schema, seed
    ├── models/
    │   └── <entidade>_model.py
    ├── controllers/
    │   ├── <entidade>_controller.py
    │   └── validators.py       # validação de entrada compartilhada — P-15
    ├── views/                  # (ou routes/) Blueprints
    │   └── <entidade>_routes.py
    ├── services/               # opcional
    │   └── <servico>_service.py
    ├── utils/                  # opcional: só helpers técnicos sem regra de negócio (ex.: time.py — P-12)
    └── middlewares/
        ├── error_handler.py
        └── auth.py             # se houver rotas protegidas (matriz de acesso do catálogo; P-06)
```

- Mantenha `python app.py` funcionando (shim na raiz). Se o projeto já usa pacotes na raiz (`models/`, `routes/`), é aceitável manter na raiz em vez de `src/`, desde que as camadas e o composition root existam.
- SQLite cru: use `sqlite3` com `?`, uma conexão por request via `flask.g` + `teardown_appcontext`.
- SQLAlchemy: `db = SQLAlchemy()` em `database.py`, `db.init_app(app)` no `create_app`, `db.session.get()` e eager loading (`joinedload`/`selectinload`).

## Estrutura-alvo — Node.js (Express)

```
<projeto>/
├── package.json                # "start": "node src/server.js" (ou mantenha o main original)
├── .env.example
└── src/
    ├── server.js               # lê config e chama app.listen
    ├── app.js                  # createApp(deps): composition root (express.json, rotas, error handler)
    ├── config/
    │   ├── index.js            # process.env + defaults seguros
    │   └── constants.js        # constantes de domínio — P-13
    ├── database/
    │   ├── connection.js       # abre o banco, helpers promisificados (run/get/all)
    │   └── schema.js           # CREATE TABLE + seed
    ├── models/
    │   └── <entidade>Model.js
    ├── controllers/
    │   └── <entidade>Controller.js
    ├── routes/                 # views HTTP
    │   └── <entidade>Routes.js
    ├── services/
    │   └── <servico>Service.js
    ├── utils/                  # opcional: helpers técnicos (ex.: logger.js — P-14)
    └── middlewares/
        ├── errorHandler.js
        └── auth.js
```

- Se o `package.json` original aponta `main`/`start` para `src/app.js`, mantenha `src/app.js` como entry point (ele pode montar a app e chamar `listen`) ou atualize o script `start` — o comando `npm start` deve continuar funcionando.
- Use `async/await`; nada de callbacks aninhados.

## Projetos já parcialmente organizados

Quando já existem `models/`, `routes/`, `services/`, `utils/`:
1. **Mantenha** os models ORM existentes; corrija-os (serialização segura, métodos de domínio, APIs deprecated).
2. **Introduza** `controllers/` e mova para lá a lógica que está nas rotas.
3. **Afine** as rotas para só fazer binding HTTP.
4. **Use** a camada `services/` existente (corrija config/segredos dela) em vez de criar outra.
5. **Crie** `config/` e o error handler central se faltarem.
6. **Converta** `utils/` genérico: validação vai para o módulo de validadores dos controllers, constantes para o módulo de constantes da config, regra de negócio para controllers. Em `utils/` só ficam helpers técnicos sem regra de negócio (datas, logger). Remova funções mortas.

## Checklist de conformidade (verifique ao final)

- [ ] Nenhum segredo literal no código; `.env.example` documenta as variáveis
- [ ] Models só com dados/persistência; queries parametrizadas
- [ ] Routes/Views sem regra de negócio e sem queries
- [ ] Controllers concentram o fluxo de cada caso de uso
- [ ] Error handler central registrado; respostas de erro em JSON consistente
- [ ] Entry point único e claro; comando de start original funciona
- [ ] Sem estado global mutável fora do composition root
- [ ] Integrações externas seguem o P-17 e foram exercitadas com o destino configurado (fake local)
- [ ] Sem arquivos legados órfãos
