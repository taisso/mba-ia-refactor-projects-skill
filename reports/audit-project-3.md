================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0
Domain:  Task Manager (tarefas, categorias, usuários, relatórios)
Database: SQLite (`sqlite:///tasks.db`) via Flask-SQLAlchemy 3.1.1 (ORM)
Files:   15 analyzed | ~1158 lines of code
Architecture: Parcialmente em camadas (models ORM e Blueprints separados, mas as rotas concentram validação, regra de negócio, consultas e serialização; sem controllers, config, error handler nem autenticação)
Date:    2026-12-16

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 5 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 3 | F-06, F-07, F-08 |
| MEDIUM | 5 | F-09, F-10, F-11, F-12, F-13 |
| LOW | 3 | F-14, F-15, F-16 |

## Findings

### F-01 [CRITICAL] Gestão de contas sem autenticação (account takeover e criação de admin)
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** routes/user_routes.py:42-90,92-132,134-151
- **Description:** `PUT /users/<id>` altera `password` (114-117), `email` (105-112), `role` (119-122) e `active` (124-125) de qualquer conta só pelo id da URL, sem identificar quem chama. `POST /users` aceita `role` do corpo (`role = data.get('role', 'user')`, linha 52; validado só contra `['user', 'admin', 'manager']`, linha 71) e cria administradores anonimamente. `DELETE /users/<id>` apaga qualquer usuário e suas tasks sem verificação.
- **Impact:** cliente anônimo envia `PUT /users/1 {"password":"x"}` e em seguida `POST /login` com `x` é aceito como o admin (account takeover); cliente anônimo envia `POST /users {"role":"admin", ...}` e obtém uma conta admin; cliente anônimo envia `PUT /users/2 {"role":"admin"}` e promove qualquer conta; cliente anônimo envia `DELETE /users/2` e apaga o usuário e todas as suas tasks.
- **Recommendation:** Exigir credencial validada por middleware (ver F-06) e aplicar a matriz de acesso (Playbook P-06): `PUT /users/<id>` → dono ou admin (rota inteira, mesmo só com `name`); campos `role` e `active` em `PUT /users/<id>` → admin; `DELETE /users/<id>` → admin; `POST /users` → público apenas com `role` `user` (omitido ou `user`); `role` diferente de `user` → admin.

### F-02 [CRITICAL] Hash de senha exposto nas respostas da API
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** models/user.py:16-25; routes/user_routes.py:33,85,129,209
- **Description:** `User.to_dict()` inclui `'password': self.password` (models/user.py:21). Esse serializador é usado em `GET /users/<id>` (33), `POST /users` (85), `PUT /users/<id>` (129) e na resposta de `POST /login` (`'user': user.to_dict()`, 209).
- **Impact:** cliente anônimo chama `GET /users/1` e recebe o hash MD5 da senha do admin (`81dc9bdb52d04dc20036dbd8313ed055` = `1234`), revertido em segundos por tabela pública; toda resposta de login/cadastro/atualização vaza o hash para logs de cliente e proxies.
- **Recommendation:** Remover `password` do `to_dict()` e de qualquer serialização de usuário (Playbook P-05).

### F-03 [CRITICAL] Senhas armazenadas com MD5 sem salt
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** models/user.py:27-32
- **Description:** `self.password = hashlib.md5(pwd.encode()).hexdigest()` (29) e comparação `self.password == hashlib.md5(pwd.encode()).hexdigest()` (32): hash rápido, sem salt e com comparação não constante.
- **Impact:** quem obtém o banco (ou o hash via F-02) recupera as senhas por rainbow table/força bruta em segundos; usuários com a mesma senha têm o mesmo hash, o que revela senhas repetidas.
- **Recommendation:** Usar derivação lenta com salt (`werkzeug.security.generate_password_hash`/`check_password_hash`, scrypt/pbkdf2) em um service de senha, com verificação compatível para hashes MD5 legados e re-hash no próximo login (Playbook P-04).

### F-04 [CRITICAL] Segredos hardcoded e modo debug ligado em 0.0.0.0
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded e debug ligado
- **File:** app.py:11,13,34; services/notification_service.py:7-10; seed.py:19,26,33
- **Description:** `app.config['SECRET_KEY'] = 'super-secret-key-123'` (app.py:13); `app.run(debug=True, host='0.0.0.0', port=5000)` (app.py:34); credenciais SMTP fixas `self.email_user = 'taskmanager@gmail.com'` / `self.email_password = 'senha123'` (notification_service.py:9-10); URI do banco fixa (app.py:11); senhas de seed `'1234'`, `'abcd'`, `'pass'` (seed.py:19,26,33).
- **Impact:** qualquer pessoa com acesso ao repositório obtém a senha SMTP e a chave de assinatura da aplicação; um request que provoca exceção (ex.: `POST /tasks {"title":"abc","priority":"x"}`) devolve a página do Werkzeug debugger com traceback e código-fonte, acessível de qualquer interface de rede (console interativo = execução remota de código).
- **Recommendation:** Ler `SECRET_KEY`, `DATABASE_URL`, `SMTP_*`, `FLASK_DEBUG`, `HOST`, `PORT` do ambiente em `config/settings.py`, com `SECRET_KEY` gerado em runtime (com aviso no log) quando ausente, debug desligado por padrão e `.env.example` documentando as variáveis (Playbook P-02).

### F-05 [CRITICAL] Módulo de relatórios acumula domínio de categorias e todas as camadas
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** routes/report_routes.py:1-223
- **Description:** O arquivo atende dois domínios — relatórios (12-155) e CRUD completo de categorias (157-223) — e em cada handler mistura validação de request (169-175), consultas ao banco (15-56, 109, 159-163), regras de negócio (cálculo de atraso 33-43, produtividade 53-68, taxa de conclusão 67, 151), serialização manual (70-99, 137-153) e persistência com `db.session` (182-188, 204-209, 217-223).
- **Impact:** mudar a regra de "task atrasada" ou o cálculo de produtividade exige editar handlers HTTP e não pode ser testado sem subir a app; quem procura o CRUD de categorias não o encontra em um módulo próprio (`grep -n "/categories" routes/report_routes.py` retorna 4 rotas no módulo de relatórios).
- **Recommendation:** Separar `routes/category_routes.py` + `controllers/category_controller.py` do relatório; mover cálculos para `controllers/report_controller.py` e consultas agregadas para o model, deixando as rotas só com binding HTTP (Playbook P-03).

### F-06 [HIGH] Token falso e nenhuma rota verifica identidade
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** routes/user_routes.py:207-211,10-25,27-40,153-183; routes/task_routes.py:11,65,85,156,225,240,273; routes/report_routes.py:12,103,157,167,190,211
- **Description:** O login devolve `'token': 'fake-jwt-token-' + str(user.id)` (user_routes.py:210), sem assinatura nem expiração, e nenhuma rota lê ou valida credencial: listagem de usuários com e-mails, tasks de qualquer usuário, relatórios e o CRUD de tasks e categorias são todos anônimos.
- **Impact:** cliente anônimo chama `GET /users` e obtém nome, e-mail e role de todos os usuários; cliente anônimo chama `GET /reports/summary` e `GET /reports/user/1` e lê a produtividade de cada usuário; cliente anônimo envia `DELETE /tasks/1` e `DELETE /categories/1` e apaga dados; qualquer um fabrica o "token" de qualquer usuário (`fake-jwt-token-1`) porque ele é só o id.
- **Recommendation:** Login emite token assinado (HMAC com `SECRET_KEY` + expiração) em um service de token, validado por middleware `@require_auth`/`@require_role` (Playbook P-06). Matriz de acesso: `POST /login` → público (anônimo por natureza); `POST /users` → público (cadastro, ver F-01); `GET /` e `GET /health` → público; `GET /users` → admin; `GET /users/<id>` → dono ou admin; `GET /users/<id>/tasks` → dono ou admin; `GET /tasks` → autenticado; `GET /tasks/<id>` → autenticado; `GET /tasks/search` → autenticado; `GET /tasks/stats` → autenticado; `POST /tasks` → autenticado; `PUT /tasks/<id>` → dono da task ou admin; `DELETE /tasks/<id>` → dono da task ou admin; `GET /reports/summary` → admin; `GET /reports/user/<id>` → dono ou admin; `GET /categories` → autenticado; `POST /categories` → admin; `PUT /categories/<id>` → admin; `DELETE /categories/<id>` → admin.

### F-07 [HIGH] Regra de negócio nas rotas e camada de services/utils ignorada
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** routes/task_routes.py:11-63,85-154,156-223,273-299; routes/user_routes.py:42-90,92-132; routes/report_routes.py:12-101,103-155; services/notification_service.py:4-48; utils/helpers.py:57-108
- **Description:** Handlers de 40-90 linhas fazem validação + consulta + cálculo + serialização (ex.: `create_task` 85-154, `summary_report` 12-101). Regras de domínio (atraso, taxa de conclusão, prioridade alta `t.priority <= 2`, report_routes.py:129) vivem nas rotas. Não existe camada de controllers. `NotificationService` (com `notify_task_assigned`) nunca é importado por nenhuma rota, e `process_task_data` (helpers.py:57) reimplementa a validação de task sem ser usado.
- **Impact:** a regra de task atrasada e as validações só são testáveis via HTTP e já divergem entre si (ver F-09/F-12); atribuir uma task a um usuário (`POST /tasks` com `user_id`) não dispara a notificação que o service foi escrito para enviar; qualquer mudança de regra exige editar várias rotas.
- **Recommendation:** Criar `controllers/` (task, user, report, category) recebendo dicts e lançando exceções de domínio; rotas ficam só com binding HTTP; regras de atraso/estatística no model/controller; `NotificationService` injetado no controller de tasks e chamado ao atribuir/reatribuir uma task (envio SMTP só quando configurado via ambiente, senão apenas registra); remover `process_task_data` e helpers mortos substituídos pelos validadores do controller (Playbook P-09).

### F-08 [HIGH] App criada na importação, sem factory nem injeção de dependência
- **Anti-pattern:** AP-08 Estado global mutável / acoplamento sem injeção de dependência
- **File:** app.py:9-31; seed.py:2; services/notification_service.py:5-10
- **Description:** `app = Flask(__name__)` com config fixa e `db.create_all()` executados no import do módulo (app.py:9-31); `seed.py` faz `from app import app, db` (seed.py:2), herdando esses efeitos; `NotificationService.__init__` fixa host/porta/credenciais e guarda notificações em lista em memória (`self.notifications = []`, linha 6), sem possibilidade de injetar outra implementação.
- **Impact:** não é possível instanciar a aplicação com outro banco ou config (testes sempre escrevem em `tasks.db`); importar `app` cria tabelas como efeito colateral; o service de e-mail não pode ser trocado por um fake em testes, e qualquer uso real tentaria conectar em `smtp.gmail.com`.
- **Recommendation:** `create_app(config)` como composition root (config, `db.init_app`, blueprints, middlewares, `create_all`), `app.py` como shim que mantém `python app.py`; `seed.py` usando `create_app()`; `NotificationService` recebendo config no construtor e criado/registrado no composition root (Playbook P-11).

### F-09 [MEDIUM] Validação de entrada ausente, divergente e com crash por tipo
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** routes/task_routes.py:96-100,113,136,167-170,182,203,261,264; routes/user_routes.py:61-65,102-103,106,115,124-125; routes/report_routes.py:180,196-202
- **Description:** `priority < 1` com string causa `TypeError` (task_routes.py:113,182); `len(title)` com número quebra (96,167); `int(priority)`/`int(user_id)` da query string sem tratamento (261,264); `PUT /categories/<id>` usa `request.get_json()` sem checar `None` (report_routes.py:196-197); `name` vazio aceito no update de usuário (user_routes.py:102-103); `active` aceita qualquer tipo (124-125); `color` sem validação (report_routes.py:180,202) apesar de `is_valid_color` existir; regras de criação e atualização copiadas e divergentes (`POST /tasks` trata `title` nulo com "Título é obrigatório", enquanto `PUT /tasks/<id>` com `"title": null` executa `len(None)` e quebra, linha 167).
- **Impact:** payload com tipo errado devolve 500 (ou a página de debug, F-04) em vez de 400; dados inválidos (nome vazio, `active: "abc"`, cor `"azul"`) são gravados.
- **Recommendation:** Validadores centralizados por entidade (tipo, obrigatoriedade, faixas) usados por criar e atualizar, lançando `ValidationError` → 400 (Playbook P-15).

### F-10 [MEDIUM] Tratamento de erro genérico e disperso, sem handler central
- **Anti-pattern:** AP-12 Tratamento de erro genérico/disperso
- **File:** routes/task_routes.py:62-63,137,151-154,204,221-223,236-238; routes/user_routes.py:87-90,130-132,149-151; routes/report_routes.py:186-188,207-209,221-223; utils/helpers.py:46,49,88
- **Description:** `except:` sem tipo em 11 pontos e `except Exception as e` em outros 3; `GET /tasks` engole qualquer erro e responde `{'error': 'Erro interno'}` (62-63); não há `@app.errorhandler`, então exceções não capturadas (F-09) viram 500 HTML do Flask/Werkzeug em vez de JSON.
- **Impact:** erros de programação ficam invisíveis (sem log) e o formato de erro varia entre JSON e HTML conforme a rota.
- **Recommendation:** Exceções de domínio (`NotFoundError`, `ValidationError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`) e um error handler central que devolve `{"error": "..."}` e loga exceções inesperadas (Playbook P-08).

### F-11 [MEDIUM] Consultas N+1 em listagens e relatórios
- **Anti-pattern:** AP-11 Query N+1
- **File:** routes/task_routes.py:41-57,275-281; routes/user_routes.py:22; routes/report_routes.py:15-30,53-56,163
- **Description:** `GET /tasks` faz `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` para cada task (42,51); `GET /users` acessa `len(u.tasks)` lazy por usuário (22); `summary_report` faz uma query `COUNT` por status e por prioridade (19-28) e `Task.query.filter_by(user_id=u.id).all()` por usuário (56); `GET /categories` conta tasks por categoria em loop (163); `task_stats` faz 5 contagens + carga total (275-281).
- **Impact:** o número de queries cresce linearmente com tasks/usuários/categorias (com 10 tasks, `GET /tasks` executa 21 queries).
- **Recommendation:** Eager loading (`selectinload`/`joinedload`) e agregações com `GROUP BY` (`func.count` por status/prioridade/usuário/categoria) nos models (Playbook P-07).

### F-12 [MEDIUM] Cálculo de atraso, serialização e listas de domínio duplicados
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** routes/task_routes.py:17-39,71-80,110,177,283-287; routes/user_routes.py:61,71,106,120,162-180; routes/report_routes.py:33-36,132-135; models/task.py:23-60; utils/helpers.py:19-23,75,110-111
- **Description:** A regra "atrasada" (`due_date < utcnow()` e status ≠ done/cancelled) aparece em 6 rotas enquanto `Task.is_overdue()` (models/task.py:50-60) nunca é chamado; o dict de task é montado à mão em task_routes.py:17-28 e user_routes.py:162-169 em vez de `to_dict()`; a regex de e-mail aparece 3 vezes (user_routes.py:61,106; helpers.py:21); a lista de status 5 vezes e a de roles 3 vezes; `validate_status`/`validate_priority` do model não são usados.
- **Impact:** mudar a regra de atraso ou a lista de status exige editar 5-6 lugares, e uma cópia esquecida faz endpoints responderem `overdue` diferente para a mesma task.
- **Recommendation:** Uma única `Task.is_overdue()` e `to_dict(include_overdue=...)` no model, constantes de domínio em `config`, um validador de e-mail compartilhado (Playbook P-15).

### F-13 [MEDIUM] Uso de APIs deprecated (utcnow, Query.get, type() ==)
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** routes/task_routes.py:31,42,51,67,72,117,122,141,158,188,195,210,215,227,285; routes/user_routes.py:29,94,136,155,172; routes/report_routes.py:35,42,45,71,105,133,192,213; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38,103; seed.py:66-67,69-70,74
- **Description:** `datetime.utcnow()` (deprecated no Python 3.12), `Model.query.get(id)` (legado no SQLAlchemy 2.x) e `type(tags) == list`. Detalhes na seção Deprecated APIs.
- **Impact:** `DeprecationWarning` hoje e quebra em versões futuras do Python/SQLAlchemy.
- **Recommendation:** `datetime.now(timezone.utc)` (mantendo o formato naive das colunas existentes), `db.session.get(Model, id)` e `isinstance(x, list)` (Playbook P-12).

### F-14 [LOW] Magic numbers e constantes definidas mas não usadas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** routes/task_routes.py:96,99,104,113,182; routes/user_routes.py:64,115; routes/report_routes.py:24-28,129,180; app.py:34; utils/helpers.py:110-116
- **Description:** Limites `3`/`200` de título, faixa `1`-`5` de prioridade, default `3`, senha mínima `4`, `'#000000'`, porta `5000` e prioridades `1..5` mapeadas para nomes no relatório, todos literais; `VALID_STATUSES`, `VALID_ROLES`, `MAX_TITLE_LENGTH` etc. existem em helpers.py:110-116 e não são usados.
- **Impact:** regras de domínio espalhadas e fáceis de divergir.
- **Recommendation:** Constantes em `config/constants.py` usadas por validadores e models (Playbook P-13).

### F-15 [LOW] `print` usado como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** routes/task_routes.py:149,153,219,234; routes/user_routes.py:83,89,147; services/notification_service.py:21,24; utils/helpers.py:39,41
- **Description:** Eventos e erros registrados com `print(f"...")`, sem nível nem destino configurável.
- **Impact:** logs sem nível/timestamp padronizado e impossíveis de filtrar em produção.
- **Recommendation:** `logging.getLogger(__name__)` com níveis (Playbook P-14).

### F-16 [LOW] Imports mortos, código morto e estilo verboso
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** app.py:7; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; models/task.py:3,38-60; models/user.py:34-38; utils/helpers.py:3-7,9-55
- **Description:** Imports não usados (`os, sys, json` em app.py:7; `json, os, sys, time` em task_routes.py:7; `hashlib, json` em user_routes.py:6; `format_date, calculate_percentage` e `json` em report_routes.py:7-8; `json` em models/task.py:3; `os, json, sys, math, hashlib` em helpers.py:3-7); funções nunca chamadas (`format_date`, `calculate_percentage`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`, `process_task_data`); `if ...: return True else: return False` (models/user.py:35-38, models/task.py:40-43); nomes curtos `u`, `t`, `c`, `p1`..`p5`.
- **Impact:** ruído na leitura e falsa impressão de que existe uma camada de utilitários em uso.
- **Recommendation:** Remover imports e funções mortas, simplificar retornos booleanos e renomear variáveis (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-67,69-70,74 | `datetime.utcnow()` (deprecated desde Python 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155; routes/report_routes.py:105,192,213 | `Model.query.get(id)` (legado SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| routes/task_routes.py:141,210; utils/helpers.py:103 | `type(tags) == list` | `isinstance(tags, list)` |
| app.py:34 | `app.run(debug=True)` fixo | `FLASK_DEBUG` via ambiente |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| GET | / | app.py:26 (index) |
| GET | /health | app.py:22 (health) |
| GET | /tasks | routes/task_routes.py:11 (get_tasks) |
| GET | /tasks/<id> | routes/task_routes.py:65 (get_task) |
| POST | /tasks | routes/task_routes.py:85 (create_task) |
| PUT | /tasks/<id> | routes/task_routes.py:156 (update_task) |
| DELETE | /tasks/<id> | routes/task_routes.py:225 (delete_task) |
| GET | /tasks/search | routes/task_routes.py:240 (search_tasks) |
| GET | /tasks/stats | routes/task_routes.py:273 (task_stats) |
| GET | /users | routes/user_routes.py:10 (get_users) |
| GET | /users/<id> | routes/user_routes.py:27 (get_user) |
| POST | /users | routes/user_routes.py:42 (create_user) |
| PUT | /users/<id> | routes/user_routes.py:92 (update_user) |
| DELETE | /users/<id> | routes/user_routes.py:134 (delete_user) |
| GET | /users/<id>/tasks | routes/user_routes.py:153 (get_user_tasks) |
| POST | /login | routes/user_routes.py:185 (login) |
| GET | /reports/summary | routes/report_routes.py:12 (summary_report) |
| GET | /reports/user/<id> | routes/report_routes.py:103 (user_report) |
| GET | /categories | routes/report_routes.py:157 (get_categories) |
| POST | /categories | routes/report_routes.py:167 (create_category) |
| PUT | /categories/<id> | routes/report_routes.py:190 (update_category) |
| DELETE | /categories/<id> | routes/report_routes.py:211 (delete_category) |

## Proposed Target Structure
O projeto já tem pacotes na raiz (`models/`, `routes/`, `services/`); eles são reaproveitados na raiz (opção prevista em mvc-guidelines.md), acrescentando as camadas que faltam.

```
task-manager-api/
├── app.py                      # shim: create_app() + app.run com HOST/PORT/FLASK_DEBUG do ambiente
├── seed.py                     # usa create_app()
├── requirements.txt
├── .env.example
├── database.py                 # db = SQLAlchemy()
├── errors.py                   # NotFoundError, ValidationError, ConflictError, UnauthorizedError, ForbiddenError
├── config/
│   ├── settings.py             # SECRET_KEY, DATABASE_URL, SMTP_*, TOKEN_TTL via os.environ
│   └── constants.py            # status, roles, limites de título/prioridade/senha, cor padrão
├── models/
│   ├── task.py                 # is_overdue(), to_dict(), queries agregadas (GROUP BY)
│   ├── user.py                 # to_dict() sem password
│   └── category.py
├── controllers/
│   ├── validators.py
│   ├── task_controller.py
│   ├── user_controller.py
│   ├── category_controller.py
│   └── report_controller.py
├── routes/                     # views (Blueprints finos)
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py
│   ├── report_routes.py
│   └── system_routes.py        # / e /health
├── services/
│   ├── notification_service.py # config injetada, SMTP opcional
│   ├── password_service.py     # hash com salt + verificação de MD5 legado
│   └── token_service.py        # token HMAC assinado com expiração
└── middlewares/
    ├── error_handler.py
    └── auth.py                 # require_auth / require_role / dono-ou-admin
```

================================
Total: 16 findings
================================
