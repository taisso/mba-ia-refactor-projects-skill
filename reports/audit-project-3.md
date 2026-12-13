================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0
Database: SQLite (`sqlite:///tasks.db`) via Flask-SQLAlchemy 3.1.1 ORM (SQLAlchemy 2.1)
Files:   15 analyzed | ~1158 lines of code
Architecture: Camadas nominais — `models/`, `routes/`, `services/`, `utils/` existem, mas as rotas concentram validação, consultas, regra de negócio e serialização; `services/` e `utils/` não são usados; sem controllers, config ou error handler central.
Date:    2026-12-13

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 5 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 4 | F-01, F-02, F-03, F-04 |
| HIGH | 3 | F-05, F-06, F-07 |
| MEDIUM | 5 | F-08, F-09, F-10, F-11, F-12 |
| LOW | 3 | F-13, F-14, F-15 |

## Findings

### F-01 [CRITICAL] Segredos hardcoded e debug ligado no código
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded e debug ligado
- **File:** app.py:11,13,34; services/notification_service.py:7-10
- **Description:** `app.config['SECRET_KEY'] = 'super-secret-key-123'`, URI do banco fixa, `app.run(debug=True, host='0.0.0.0', port=5000)`; o serviço de e-mail traz `self.email_user = 'taskmanager@gmail.com'` e `self.email_password = 'senha123'` no construtor.
- **Impact:** Segredo de sessão e senha SMTP vazam pelo VCS; com `debug=True` em `0.0.0.0` o debugger do Werkzeug fica exposto na rede, permitindo execução remota de código.
- **Recommendation:** Centralizar configuração em `config/settings.py` lendo do ambiente (`SECRET_KEY`, `DATABASE_URL`, `SMTP_*`, `FLASK_DEBUG`, `PORT`), gerar `SECRET_KEY` aleatório em dev com aviso no log e criar `.env.example` (Playbook P-02).

### F-02 [CRITICAL] Senhas armazenadas com MD5 sem salt
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** models/user.py:3,27-32
- **Description:** `self.password = hashlib.md5(pwd.encode()).hexdigest()` e comparação `self.password == hashlib.md5(pwd.encode()).hexdigest()`.
- **Impact:** MD5 sem salt é quebrado por rainbow tables em segundos; a comparação com `==` ainda é suscetível a timing attack.
- **Recommendation:** Usar `werkzeug.security.generate_password_hash` / `check_password_hash` (scrypt/pbkdf2 com salt), mantendo verificação legada de MD5 com rehash no próximo login (Playbook P-04).

### F-03 [CRITICAL] Hash de senha exposto nas respostas da API
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** models/user.py:16-25; routes/user_routes.py:33,85-86,129,209
- **Description:** `User.to_dict()` inclui `'password': self.password`, e esse dict é devolvido em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e no corpo de `POST /login` (`'user': user.to_dict()`).
- **Impact:** Qualquer cliente obtém o hash MD5 de qualquer usuário (combinado com F-02, equivale à senha em texto).
- **Recommendation:** Remover `password` do serializador (Playbook P-05).

### F-04 [CRITICAL] Operações administrativas sem autenticação/autorização
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** routes/user_routes.py:52,71-72,119-122,134-151; routes/report_routes.py:211-223
- **Description:** `DELETE /users/<id>` apaga o usuário e todas as suas tasks sem nenhuma verificação de identidade; `POST /users` aceita `role: 'admin'` vindo do corpo e `PUT /users/<id>` permite trocar o `role` de qualquer usuário (escalonamento de privilégio); `DELETE /categories/<id>` é aberto.
- **Impact:** Qualquer cliente anônimo pode apagar usuários/dados em massa ou se autopromover a administrador.
- **Recommendation:** Middleware de autorização (token assinado + papel `admin`) para exclusões e alteração de `role` (Playbook P-06).

### F-05 [HIGH] Rotas gordas com regra de negócio; camadas `services/` e `utils/` ignoradas
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** routes/task_routes.py:11-63,85-154,156-223,273-299; routes/user_routes.py:42-90,92-132,153-183; routes/report_routes.py:12-101,103-155; services/notification_service.py:4-48; utils/helpers.py:57-108
- **Description:** Handlers de 50-90 linhas que validam payload, consultam, calculam atraso/taxas de conclusão e serializam (ex.: `summary_report` com 90 linhas). `NotificationService` nunca é importado e `process_task_data` (validação de task) nunca é chamado — as rotas reimplementam tudo.
- **Impact:** Lógica impossível de testar isoladamente e de reutilizar; mudanças de regra exigem editar várias rotas.
- **Recommendation:** Criar `controllers/` (task, user, category, report) com as regras; rotas apenas fazem binding HTTP → controller → resposta (Playbook P-09).

### F-06 [HIGH] Login emite token falso e nenhuma rota o verifica
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** routes/user_routes.py:185-211
- **Description:** `'token': 'fake-jwt-token-' + str(user.id)` — token previsível, sem assinatura, e não existe nenhum middleware que o valide.
- **Impact:** Qualquer um forja o token de qualquer usuário; não há identidade nas demais rotas.
- **Recommendation:** Gerar token assinado (HMAC com `SECRET_KEY`, via `itsdangerous` já presente no Flask) e validá-lo em middleware usado pelas rotas administrativas, mantendo o campo `token` na resposta (Playbooks P-06/P-11).

### F-07 [HIGH] App global criado na importação e serviço com config/estado embutidos
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** app.py:9-31; services/notification_service.py:5-10,31-36; seed.py:2
- **Description:** `app = Flask(__name__)` em nível de módulo com `db.create_all()` executado no import; `seed.py` depende desse import com efeito colateral. `NotificationService` monta a própria configuração SMTP e guarda notificações numa lista em memória (`self.notifications = []`).
- **Impact:** Impossível criar a app com outra configuração (testes, outro banco); importar o módulo já toca o banco; estado em memória se perde e não é compartilhado entre workers.
- **Recommendation:** `create_app()` como composition root, config injetada, serviço recebendo settings no construtor (Playbook P-11).

### F-08 [MEDIUM] Consultas N+1 e um COUNT por valor de enum
- **Anti-pattern:** AP-11 Query N+1
- **File:** routes/task_routes.py:41-57,275-279; routes/user_routes.py:22; routes/report_routes.py:15-28,53-56,159-163
- **Description:** `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` dentro do loop de tasks; `len(u.tasks)` (lazy load) por usuário; `Task.query.filter_by(user_id=u.id).all()` por usuário no resumo; `Task.query.filter_by(category_id=c.id).count()` por categoria; 4 COUNTs por status e 5 por prioridade.
- **Impact:** Número de queries cresce linearmente com os dados (ex.: `GET /tasks` com 1000 tasks ≈ 2001 queries).
- **Recommendation:** `joinedload`/`selectinload` e agregações `GROUP BY` (`func.count`) (Playbook P-07).

### F-09 [MEDIUM] Tratamento de erros disperso com `except:` genérico e sem handler central
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** routes/task_routes.py:62-63,137,151-154,204,221-223,236-238; routes/user_routes.py:87-90,130-132,149-151; routes/report_routes.py:186-188,207-209,221-223; utils/helpers.py:46,49,88; app.py (ausência de `errorhandler`)
- **Description:** 13 blocos `except:`/`except Exception` repetidos nas rotas, cada um com sua mensagem; `get_tasks` envolve o handler inteiro em `try/except:` silenciando qualquer erro; não existe `@app.errorhandler`, então exceções não previstas (ver F-10) viram páginas HTML 500.
- **Impact:** Bugs mascarados, formato de erro inconsistente (JSON vs HTML), diagnóstico difícil.
- **Recommendation:** Exceções de domínio (`NotFoundError`, `ValidationError`, `ConflictError`) + error handler central que devolve `{"error": ...}` (Playbook P-08).

### F-10 [MEDIUM] Validação de entrada ausente, duplicada e divergente
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** routes/task_routes.py:92-114,166-184,260-264; routes/user_routes.py:54-72,102-125; routes/report_routes.py:173-180,196-202
- **Description:** `priority < 1` quebra com string (`"priority": "a"` → TypeError 500); `len(data['title'])` quebra com `null`; `int(priority)` em `/tasks/search?priority=x` → 500; `update_category` usa `'name' in data` sem tratar `None`; `name`/`active`/`color` sem validação de tipo/formato (`is_valid_color` existe e não é usado); regras repetidas entre create e update de task/user com mensagens diferentes (`'Formato de data inválido. Use YYYY-MM-DD'` vs `'Formato de data inválido'`).
- **Impact:** Erros 500 provocáveis pelo cliente e dados inconsistentes no banco.
- **Recommendation:** Validadores únicos por entidade (`validators.py`) usados por create e update, com erros 400 padronizados (Playbook P-15).

### F-11 [MEDIUM] Uso de APIs deprecated
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** routes/task_routes.py:31,42,51,67,72,117,122,141,158,188,195,210,215,227,285; routes/user_routes.py:29,94,136,155,172; routes/report_routes.py:35,42,45,71,105,133,192,213; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38,103; app.py:34
- **Description:** `datetime.utcnow()` (deprecated no Python 3.12, versão em uso), `Model.query.get(id)` (legado no SQLAlchemy 2.x — instalado 2.1), `type(x) == list` e `app.run(debug=True)` fixo. Detalhes na seção Deprecated APIs.
- **Impact:** `DeprecationWarning`/`LegacyAPIWarning` hoje e quebra em versões futuras.
- **Recommendation:** `datetime.now(timezone.utc)` (mantendo valores naive em UTC para compatibilidade com o SQLite), `db.session.get(Model, id)`, `isinstance`, `FLASK_DEBUG` via ambiente (Playbook P-12).

### F-12 [MEDIUM] Cálculo de atraso, serialização e validações duplicados
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** routes/task_routes.py:17-39,71-80,283-287,296; routes/user_routes.py:61,106,162-180; routes/report_routes.py:33-37,67,132-135,151; models/task.py:50-60; utils/helpers.py:14-23
- **Description:** A regra "atrasada" (`due_date < utcnow() and status not in done/cancelled`) aparece 6 vezes nas rotas, embora `Task.is_overdue()` exista e não seja usado; o dict de task é montado à mão em `get_tasks` e `get_user_tasks` apesar de `Task.to_dict()`; regex de e-mail copiada 3 vezes; taxa de conclusão calculada 3 vezes enquanto `calculate_percentage` é importado e não usado.
- **Impact:** Correções precisam ser replicadas em vários lugares; risco de divergência de regra.
- **Recommendation:** Usar `Task.is_overdue()`/`to_dict()` e helpers únicos nos controllers (Playbook P-15).

### F-13 [LOW] Magic numbers e listas literais repetidas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** routes/task_routes.py:96,99,104,110,113,167,169,177,182; routes/user_routes.py:64,71,115,120; routes/report_routes.py:24-28,129,180; models/task.py:39,46; utils/helpers.py:75,110-116; app.py:34
- **Description:** `['pending', 'in_progress', 'done', 'cancelled']` repetida 4 vezes, `['user', 'admin', 'manager']` 2 vezes, limites `3`/`200` de título, `4` de senha, faixa `1..5` de prioridade, cor `'#000000'`, porta `5000` — as constantes `VALID_STATUSES`, `VALID_ROLES`, `MAX_TITLE_LENGTH` etc. já existem em `utils/helpers.py:110-116` mas não são usadas.
- **Impact:** Mudar uma regra exige caçar literais; valores divergem facilmente.
- **Recommendation:** Constantes de domínio em `config/settings.py` (ou `constants.py`) usadas em todo o código (Playbook P-13).

### F-14 [LOW] `print` usado como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** routes/task_routes.py:149,153,219,234; routes/user_routes.py:83,89,147; services/notification_service.py:21,24; utils/helpers.py:39,41
- **Description:** Eventos e erros registrados com `print(f"Task criada: ...")`, `print(f"ERRO: {str(e)}")`.
- **Impact:** Sem nível, timestamp padronizado ou destino configurável; erros se perdem.
- **Recommendation:** Usar `logging` (`app.logger` / `logging.getLogger(__name__)`) (Playbook P-14).

### F-15 [LOW] Imports mortos, código não usado e estilo verboso
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** app.py:7; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; models/task.py:3,38-48; models/user.py:34-38; utils/helpers.py:3-7,9-55; services/notification_service.py:4-48
- **Description:** `import os, sys, json` (app.py), `import json, os, sys, time` (task_routes), `hashlib, json` (user_routes), `json`, `format_date`, `calculate_percentage` (report_routes), `json` (models/task.py), `os, json, sys, math, hashlib` (helpers) sem uso; todo `utils/helpers.py`, `NotificationService`, `Task.validate_status/validate_priority` e `User.is_admin` são código morto; padrão `if cond: return True else: return False`; nomes curtos (`u`, `t`, `c`, `p1..p5`).
- **Impact:** Ruído, falsa impressão de que há camadas/validações em uso.
- **Recommendation:** Remover imports e funções mortas, simplificar retornos booleanos, renomear variáveis (Playbook P-16).

> Observação: não há SQL Injection (AP-01). Todo acesso a dados usa o ORM; a busca `Task.title.like(f'%{query}%')` (routes/task_routes.py:252) gera bind parameter.

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133; models/task.py:15-16,52; models/user.py:14; models/category.py:11; services/notification_service.py:35; utils/helpers.py:38; seed.py:66,67,69,70,74 | `datetime.utcnow()` (deprecated no Python 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155; routes/report_routes.py:105,192,213 | `Model.query.get(id)` (legado no SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| routes/task_routes.py:141,210; utils/helpers.py:103 | `type(tags) == list` | `isinstance(tags, list)` |
| app.py:34 | `app.run(debug=True)` fixo | `FLASK_DEBUG` via ambiente |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| GET | /health | app.py:22 |
| GET | / | app.py:26 |
| GET | /tasks | routes/task_routes.py:11 |
| GET | /tasks/<int:task_id> | routes/task_routes.py:65 |
| POST | /tasks | routes/task_routes.py:85 |
| PUT | /tasks/<int:task_id> | routes/task_routes.py:156 |
| DELETE | /tasks/<int:task_id> | routes/task_routes.py:225 |
| GET | /tasks/search | routes/task_routes.py:240 |
| GET | /tasks/stats | routes/task_routes.py:273 |
| GET | /users | routes/user_routes.py:10 |
| GET | /users/<int:user_id> | routes/user_routes.py:27 |
| POST | /users | routes/user_routes.py:42 |
| PUT | /users/<int:user_id> | routes/user_routes.py:92 |
| DELETE | /users/<int:user_id> | routes/user_routes.py:134 |
| GET | /users/<int:user_id>/tasks | routes/user_routes.py:153 |
| POST | /login | routes/user_routes.py:185 |
| GET | /reports/summary | routes/report_routes.py:12 |
| GET | /reports/user/<int:user_id> | routes/report_routes.py:103 |
| GET | /categories | routes/report_routes.py:157 |
| POST | /categories | routes/report_routes.py:167 |
| PUT | /categories/<int:cat_id> | routes/report_routes.py:190 |
| DELETE | /categories/<int:cat_id> | routes/report_routes.py:211 |

## Proposed Target Structure
Projeto já parcialmente em camadas: mantém os pacotes na raiz (permitido pelas guidelines) e adiciona o que falta.

```
task-manager-api/
├── app.py                       # shim: create_app() + app.run(); `python app.py` continua funcionando
├── database.py                  # db = SQLAlchemy()
├── seed.py                      # usa create_app()
├── requirements.txt
├── .env.example
├── config/
│   └── settings.py              # Settings via os.environ + constantes de domínio (status, roles, limites)
├── models/
│   ├── task.py                  # to_dict, is_overdue (com overdue), sem utcnow
│   ├── user.py                  # hash seguro, to_dict sem password
│   └── category.py
├── controllers/
│   ├── task_controller.py
│   ├── user_controller.py       # inclui login / emissão de token
│   ├── category_controller.py
│   └── report_controller.py     # agregações GROUP BY
├── routes/                      # Blueprints finos (views)
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py
│   └── report_routes.py
├── services/
│   ├── notification_service.py  # config injetada, logging
│   └── auth_service.py          # token assinado (itsdangerous) + hash de senha
├── middlewares/
│   ├── error_handler.py         # exceções de domínio → {"error": ...}
│   └── auth.py                  # @require_admin para rotas administrativas
└── utils/
    └── validators.py            # validação única de task/user/category
```

================================
Total: 15 findings
================================
