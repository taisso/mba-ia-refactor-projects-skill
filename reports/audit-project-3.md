================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0
Domain:  Gerenciador de tarefas (tasks, users, categories)
Database: SQLite (`tasks.db`) via Flask-SQLAlchemy ORM
Files:   15 analyzed | ~1158 lines of code
Architecture: Camadas nominais
Date:    2026-12-19

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 6 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 3 | F-06, F-07, F-08 |
| MEDIUM | 6 | F-09, F-10, F-11, F-12, F-13, F-14 |
| LOW | 3 | F-15, F-16, F-17 |

## Findings

### F-01 [CRITICAL] Tomada de conta e escalada de privilégio sem autenticação nas rotas de usuário
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** routes/user_routes.py:27-40,42-90,92-132,134-151
- **Description:** `PUT /users/<id>` altera `password` (`user.set_password(data['password'])`, linha 117), `email` (112), `role` (122) e `active` (125) de qualquer conta só pelo id da URL, sem nenhuma verificação de quem chama. `POST /users` aceita `role = data.get('role', 'user')` (52, 71-78) e cria contas `admin` anonimamente. `DELETE /users/<id>` (134-151) apaga qualquer conta e suas tasks. `GET /users/<id>` (27-40) devolve o hash da senha (via `to_dict`, F-02).
- **Impact:** cliente anônimo envia `PUT /users/1 {"password":"x"}` e passa a logar como o admin com `POST /login`; cliente anônimo envia `POST /users {"role":"admin",...}` e obtém uma conta admin; cliente anônimo envia `PUT /users/2 {"role":"admin"}` e promove qualquer conta; cliente anônimo envia `DELETE /users/1` e apaga o admin e suas tasks; cliente anônimo lê `GET /users/1` e obtém o hash da senha do admin.
- **Recommendation:** Middleware de autenticação com token assinado (F-06) e autorização por rota (Playbook P-06): `GET /users/<id>` → dono ou admin; `PUT /users/<id>` → dono ou admin, com `role` e `active` exigindo admin; `DELETE /users/<id>` → dono ou admin; `POST /users` → público (cadastro de conta), mas `role` diferente de `user` exige admin.

### F-02 [CRITICAL] Hash de senha exposto nas respostas da API
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** models/user.py:21; routes/user_routes.py:33,85,129,209
- **Description:** `User.to_dict()` inclui `'password': self.password` (models/user.py:21) e é usado em `GET /users/<id>` (user_routes.py:33), `POST /users` (85), `PUT /users/<id>` (129) e `POST /login` (209).
- **Impact:** cliente anônimo envia `GET /users/1` e recebe o hash MD5 da senha do admin, que é revertido por tabela pública (F-03) e permite login como admin; toda resposta de login/cadastro devolve o hash da própria senha.
- **Recommendation:** Remover `password` do `to_dict` e de qualquer serialização de usuário (Playbook P-05).

### F-03 [CRITICAL] Senhas armazenadas com MD5 sem salt
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** models/user.py:29,32
- **Description:** `self.password = hashlib.md5(pwd.encode()).hexdigest()` e comparação `self.password == hashlib.md5(pwd.encode()).hexdigest()`.
- **Impact:** quem obtém o banco ou a resposta de F-02 vê `81dc9bdb52d04dc20036dbd8313ed055` para a senha do admin e recupera `1234` por lookup em segundos; senhas iguais geram hashes iguais em todas as contas.
- **Recommendation:** Hash lento com salt (scrypt/pbkdf2 via `werkzeug.security`) em `set_password`/`check_password`, isolado em um service de senha (Playbook P-04).

### F-04 [CRITICAL] Segredos hardcoded, debug ligado e senhas literais no seed
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded e debug ligado
- **File:** app.py:11,13,34; services/notification_service.py:7-10; seed.py:19,26,33
- **Description:** `app.config['SECRET_KEY'] = 'super-secret-key-123'` (app.py:13), URI do banco fixa (11), `app.run(debug=True, host='0.0.0.0', port=5000)` (34); credenciais SMTP fixas `email_user = 'taskmanager@gmail.com'`, `email_password = 'senha123'` (notification_service.py:7-10); seed cria o admin com `u1.set_password('1234')` (seed.py:19) e as outras contas com `'abcd'` (26) e `'pass'` (33).
- **Impact:** qualquer pessoa com acesso ao repositório conhece a `SECRET_KEY` que assinaria sessões/tokens e a senha da conta SMTP; quem roda o seed em qualquer ambiente cria `joao@email.com` / `1234` com role admin, e um cliente anônimo faz `POST /login` com essas credenciais e entra como admin; com `debug=True` em `0.0.0.0`, uma requisição que gera exceção (ex.: `POST /tasks {"title":"abc","priority":"alta"}`) devolve a página do Werkzeug Debugger com traceback e código-fonte.
- **Recommendation:** Ler `SECRET_KEY`, `DATABASE_URL`, `DEBUG`, `PORT` e `SMTP_*` do ambiente (`config/settings.py` + `.env.example`), com segredo gerado em runtime em dev e debug desligado por padrão; senhas do seed via `SEED_*` ou geradas e exibidas uma vez (Playbook P-02).

### F-05 [CRITICAL] `report_routes.py` mistura relatórios e CRUD de categorias com regra, validação e serialização
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** routes/report_routes.py:1-223
- **Description:** O mesmo módulo atende dois domínios (relatórios em 12-155, CRUD de categorias em 157-223) e acumula registro de rotas, validação de request (170-175), regras de negócio (cálculo de atraso e produtividade em 30-68, 119-135), persistência (`db.session.add/commit/delete`, 183-219) e serialização manual (70-99, 137-153).
- **Impact:** mudar a regra de atraso ou o formato de categoria exige editar o arquivo de relatórios; nada é testável sem subir HTTP e banco; a rota `/categories` não é encontrada por quem procura em um módulo de categorias.
- **Recommendation:** Separar `routes/category_routes.py` + `controllers/category_controller.py` de `routes/report_routes.py` + `controllers/report_controller.py`; rotas só fazem binding HTTP (Playbook P-03).

### F-06 [HIGH] Token de login falso e nenhuma rota verifica identidade
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** routes/user_routes.py:185-211; routes/task_routes.py:11,65,85,156,225,240,273; routes/user_routes.py:10,153; routes/report_routes.py:12,103,157,167,190,211
- **Description:** `POST /login` devolve `'token': 'fake-jwt-token-' + str(user.id)` (user_routes.py:210), previsível e sem assinatura; nenhuma rota lê ou valida token, então toda leitura e escrita de tasks, categorias e relatórios é anônima.
- **Impact:** cliente anônimo lista todas as tasks (`GET /tasks`) e usuários (`GET /users`) com e-mails; cliente anônimo envia `PUT /tasks/1 {"status":"done"}` ou `DELETE /tasks/1` e altera/apaga tasks de outro usuário; cliente anônimo envia `DELETE /categories/1` e apaga uma categoria; cliente anônimo lê `GET /reports/summary`; qualquer um forja o token `fake-jwt-token-1` sem saber a senha.
- **Recommendation:** Login emite token HMAC assinado com `SECRET_KEY` (campo `token` mantido) e um middleware o valida (Playbook P-06). Níveis por rota: `GET /tasks` → admin (listagem global); `GET /tasks/search` → admin (listagem global); `GET /tasks/stats` → admin (relatório); `GET /tasks/<id>` → dono (`task.user_id`) ou admin; `POST /tasks` → autenticado (dono do `user_id`; atribuir a outro usuário exige admin); `PUT /tasks/<id>` → dono ou admin (reatribuir `user_id` a outro exige admin); `DELETE /tasks/<id>` → dono ou admin; `GET /users` → admin; `GET /users/<id>/tasks` → dono ou admin; `GET /reports/summary` → admin; `GET /reports/user/<id>` → dono ou admin; `GET /categories` → autenticado; `POST /categories` → admin; `PUT /categories/<id>` → admin; `DELETE /categories/<id>` → admin; `POST /login`, `GET /health`, `GET /` → público (anônimos por natureza: entrada de credencial, health check e identificação da API).

### F-07 [HIGH] Regra de negócio nas rotas; `services/` e `utils/` existentes não são usados
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** routes/task_routes.py:11-63,85-154,156-223,273-299; routes/user_routes.py:42-90,92-132; routes/report_routes.py:12-101; services/notification_service.py:27-41; utils/helpers.py:57-108
- **Description:** Handlers de 50-90 linhas fazem validação + consulta + cálculo de atraso/estatísticas + persistência + serialização (ex.: `create_task` 85-154, `summary_report` 12-101). Não existe camada de controllers. `NotificationService.notify_task_assigned` (notification_service.py:27) nunca é chamado ao atribuir uma task, e `process_task_data` (helpers.py:57) duplica a validação de task sem uso.
- **Impact:** regras de status/prioridade/atraso só são testáveis via HTTP; alterar a regra de "atrasada" exige editar 6 trechos em 3 arquivos (F-12); o usuário atribuído a uma task nunca é notificado, embora o service exista para isso.
- **Recommendation:** Criar `controllers/` (task, user, category, report) com o fluxo de cada caso de uso e validação compartilhada em `controllers/validators.py`; rotas só fazem binding HTTP; o controller de task chama `NotificationService.notify_task_assigned` (injetado) ao criar/reatribuir uma task com `user_id`; remover `process_task_data` morto (Playbook P-09).

### F-08 [HIGH] App e schema criados na importação do módulo, sem factory
- **Anti-pattern:** AP-08 Estado global mutável / acoplamento sem injeção de dependência
- **File:** app.py:9-31; seed.py:2
- **Description:** `app = Flask(__name__)`, a configuração fixa e `db.create_all()` (app.py:30-31) rodam no import de `app.py`; `seed.py` faz `from app import app, db` (seed.py:2) e herda essa instância. Não há `create_app(config)`, e serviços (ex.: `NotificationService`) não têm ponto de injeção.
- **Impact:** qualquer teste que importe a app cria/usa `tasks.db` real e não consegue trocar a URI do banco nem substituir o serviço de e-mail por um fake.
- **Recommendation:** Composition root `create_app(settings=None)` que carrega config, inicializa o banco, registra blueprints/middlewares e cria os serviços injetados (`app.extensions`); `app.py` e `seed.py` usam a factory; `python app.py` continua funcionando (Playbook P-11).

### F-09 [MEDIUM] Queries N+1 em listagens e relatórios
- **Anti-pattern:** AP-11 Query N+1
- **File:** routes/task_routes.py:41-57,275-281; routes/user_routes.py:22; routes/report_routes.py:15-28,53-56,163
- **Description:** `GET /tasks` faz `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` por task (task_routes.py:42,51); `GET /users` acessa `len(u.tasks)` (lazy) por usuário (user_routes.py:22); `GET /reports/summary` faz uma query de tasks por usuário (report_routes.py:56) e 11 `COUNT` separados por status/prioridade (15-28); `GET /categories` faz um `COUNT` por categoria (163); `GET /tasks/stats` faz 5 `COUNT` + carrega todas as tasks (275-281).
- **Impact:** com N tasks, `GET /tasks` executa 1 + 2N queries; o tempo de resposta cresce linearmente com o volume.
- **Recommendation:** Eager loading (`joinedload`/`selectinload`) e agregações com `GROUP BY` (`func.count`) nos models (Playbook P-07).

### F-10 [MEDIUM] Validação de entrada ausente, inconsistente e duplicada
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** routes/task_routes.py:96-114,166-184,260-264; routes/user_routes.py:102-103,124-125; routes/report_routes.py:180,196-202
- **Description:** `priority < 1` com string (task_routes.py:113,182) e `len(data['title'])` com `null` (167) lançam `TypeError`; `int(priority)`/`int(user_id)` na busca (261,264) lançam `ValueError`; `PUT /categories/<id>` usa `'name' in data` sem tratar `None` (report_routes.py:196-197) e aceita qualquer `color` (180, 202) apesar de `is_valid_color` existir; `PUT /users/<id>` aceita `name` vazio e `active` de qualquer tipo (user_routes.py:103,125). As regras de criação e atualização de task são cópias divergentes (mensagens e checagens diferentes).
- **Impact:** `POST /tasks {"title":"abc","priority":"alta"}` responde 500 (página de debug, F-04) em vez de 400; `GET /tasks/search?priority=x` responde 500; dados inválidos (cor `"azul"`, nome vazio) são gravados.
- **Recommendation:** Validadores compartilhados em `controllers/validators.py` usados por criar e atualizar, levantando `ValidationError` → 400 (Playbook P-15).

### F-11 [MEDIUM] Tratamento de erro genérico e disperso, sem handler central
- **Anti-pattern:** AP-12 Tratamento de erro genérico/disperso
- **File:** routes/task_routes.py:62-63,137,151-154,204,221-223,236-238; routes/user_routes.py:87-90,130-132,149-151; routes/report_routes.py:186-188,207-209,221-223; utils/helpers.py:46,49,88; app.py:9-34
- **Description:** `except:` sem tipo em 12 pontos e `except Exception as e` repetido em cada handler, cada um com mensagem própria (`'Erro interno'`, `'Erro ao atualizar'`, `'Erro ao deletar'`); `GET /tasks` engole qualquer erro (62-63). Não existe `@app.errorhandler`, então 404/405/415 e exceções não tratadas saem em HTML.
- **Impact:** erros reais são mascarados sem log (impossível diagnosticar o 500 de `GET /tasks`); clientes recebem formatos de erro diferentes (JSON ou HTML) conforme a rota.
- **Recommendation:** Exceções de domínio (`NotFoundError`, `ValidationError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`) e um error handler central que responde `{"error": ...}` e loga as exceções inesperadas (Playbook P-08).

### F-12 [MEDIUM] Cálculo de atraso, serialização e regras duplicados; métodos do model ignorados
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** routes/task_routes.py:17-39,71-80,283-287; routes/user_routes.py:15-23,61,106,162-180; routes/report_routes.py:33-36,132-135; models/task.py:38-60; utils/helpers.py:19-23,57-108
- **Description:** A regra "atrasada" (`due_date < utcnow()` e status ≠ done/cancelled) aparece em 6 lugares, enquanto `Task.is_overdue()` (models/task.py:50) não é usado; `GET /tasks` monta à mão o mesmo dict de `Task.to_dict()` (task_routes.py:17-28); a regex de e-mail é copiada em user_routes.py:61,106 enquanto `validate_email` (helpers.py:19) não é usado; `validate_status`/`validate_priority` do model não são usados.
- **Impact:** uma mudança na regra de atraso ou no formato da task precisa ser repetida em vários arquivos, e uma cópia esquecida faz endpoints divergirem.
- **Recommendation:** Uma fonte única: `Task.is_overdue()` e serializadores no model, validação em `controllers/validators.py`; remover as cópias (Playbook P-15).

### F-13 [MEDIUM] APIs deprecated (`datetime.utcnow`, `Query.get`)
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** routes/task_routes.py:31,42,51,67,72,117,122,158,188,195,215,227,285; routes/user_routes.py:29,94,136,155,172; routes/report_routes.py:35,42,45,71,105,133,192,213; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-67,69-70,74
- **Description:** `datetime.utcnow()` (deprecated no Python 3.12) e `Model.query.get(id)` (legado no SQLAlchemy 2.x, emite `LegacyAPIWarning`).
- **Impact:** warnings em runtime e quebra quando as APIs forem removidas.
- **Recommendation:** `datetime.now(timezone.utc)` via helper em `utils/time.py` (mantendo datetimes naive em UTC para o formato atual) e `db.session.get(Model, id)` (Playbook P-12).

### F-14 [MEDIUM] Integração SMTP frágil (mensagem por string, sem timeout, host fixo)
- **Anti-pattern:** AP-19 Integração externa frágil
- **File:** services/notification_service.py:7-10,15-25,28-30
- **Description:** `message = f"Subject: {subject}\n\n{body}"` + `server.sendmail(...)` (18-19) com assunto `"Nova task atribuída: ..."` (28) e corpo `"Olá ..."` (29); `smtplib.SMTP(self.email_host, self.email_port)` sem `timeout` (15); host/porta/usuário fixos (7-10); sem `From`/`To`; falha registrada só com `print` (24). Hoje nunca é chamada.
- **Impact:** com SMTP configurado, todo e-mail de atribuição lança `UnicodeEncodeError` (acento no assunto) e nunca é entregue; um servidor SMTP lento trava a requisição indefinidamente; um título com `\n` injeta cabeçalhos.
- **Recommendation:** `EmailMessage` + `send_message`, `timeout`, host/porta/credenciais/remetente via ambiente, envio pulado e logado quando não configurado, falha capturada na fronteira com `logger.exception` e retorno `False` (Playbook P-17).

### F-15 [LOW] Magic numbers e listas literais repetidas; constantes definidas e não usadas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** routes/task_routes.py:96,99,104,110,113,167,169,177,182; routes/user_routes.py:64,71,115,120; routes/report_routes.py:24-28,129,180; models/task.py:39,46; utils/helpers.py:110-116; app.py:34
- **Description:** Status `['pending', 'in_progress', 'done', 'cancelled']`, roles `['user', 'admin', 'manager']`, limites de título `3`/`200`, senha mínima `4`, prioridade `1..5`, cor `'#000000'` e porta `5000` repetidos como literais; `VALID_STATUSES`, `VALID_ROLES`, `MAX_TITLE_LENGTH` etc. (helpers.py:110-116) existem e não são usados.
- **Impact:** alterar um limite exige caçar literais em vários arquivos.
- **Recommendation:** `config/constants.py` como fonte única, importada por models/controllers (Playbook P-13).

### F-16 [LOW] `print` como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** routes/task_routes.py:149,153,219,234; routes/user_routes.py:83,89,147; services/notification_service.py:21,24; utils/helpers.py:39,41
- **Description:** Eventos e erros registrados com `print(f"Task criada: ...")`, `print(f"ERRO: {str(e)}")`.
- **Impact:** sem nível, sem timestamp padronizado e sem destino configurável; erros se perdem no stdout.
- **Recommendation:** `logging.getLogger(__name__)` com níveis (Playbook P-14). O `print` de resumo do `seed.py` (93-96) é saída de CLI e pode ficar.

### F-17 [LOW] Imports mortos, funções mortas, estilo obsoleto e nomes curtos
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** app.py:7; routes/task_routes.py:7,141,210; routes/user_routes.py:6; routes/report_routes.py:7-8; models/task.py:3,40-43; models/user.py:34-38; utils/helpers.py:2-7,9-55,103
- **Description:** `import os, sys, json, datetime` (app.py:7, só `datetime` usado), `import json, os, sys, time` (task_routes.py:7), `import hashlib, json, re` (user_routes.py:6, só `re`), `format_date, calculate_percentage` e `json` importados sem uso (report_routes.py:7-8), `json` (models/task.py:3); helpers mortos (`format_date`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`, `validate_email`); `type(tags) == list` (task_routes.py:141,210; helpers.py:103); `if ...: return True else: return False` (models/task.py:40-43; models/user.py:35-38); nomes `u`, `t`, `c`, `p1..p5`.
- **Impact:** ruído de leitura e falsa impressão de dependências e utilidades em uso.
- **Recommendation:** Remover imports e funções mortas, `isinstance`, retornos booleanos diretos e nomes descritivos (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-67,69-70,74 | `datetime.utcnow()` / `default=datetime.utcnow` (deprecated no Python 3.12) | `datetime.now(timezone.utc)` (helper `utc_now()` em `utils/time.py`) |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155; routes/report_routes.py:105,192,213 | `Model.query.get(id)` (legado no SQLAlchemy 2.x) | `db.session.get(Model, id)` |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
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
| GET | /health | app.py:22 (health) |
| GET | / | app.py:26 (index) |

## Proposed Target Structure
```
task-manager-api/
├── app.py                      # create_app(): composition root; `python app.py` continua funcionando
├── database.py                 # db = SQLAlchemy()
├── seed.py                     # usa create_app(); senhas via SEED_* ou geradas
├── requirements.txt
├── .env.example
├── errors.py                   # NotFoundError, ValidationError, ConflictError, UnauthorizedError, ForbiddenError
├── config/
│   ├── settings.py             # SECRET_KEY, DATABASE_URL, DEBUG, PORT, SMTP_* via os.environ
│   └── constants.py            # status, roles, limites
├── models/
│   ├── task.py                 # Task + is_overdue + serialização + agregações
│   ├── user.py                 # User sem senha no to_dict
│   └── category.py
├── controllers/
│   ├── task_controller.py
│   ├── user_controller.py
│   ├── category_controller.py
│   ├── report_controller.py
│   └── validators.py
├── routes/                     # Views: Blueprints finos
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py
│   ├── report_routes.py
│   └── system_routes.py        # /health, /
├── services/
│   ├── notification_service.py # SMTP com EmailMessage, timeout, config por ambiente
│   ├── password_service.py     # hash scrypt/pbkdf2
│   └── token_service.py        # token HMAC assinado
├── middlewares/
│   ├── error_handler.py
│   └── auth.py                 # require_auth / require_admin / dono ou admin
└── utils/
    └── time.py                 # utc_now()
```

================================
Total: 17 findings
================================
