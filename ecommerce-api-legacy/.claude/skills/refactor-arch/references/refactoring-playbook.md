# Playbook de Refatoração (Fase 3)

Padrões concretos de transformação, um por anti-pattern do catálogo. Cada padrão traz **antes/depois**. Os caminhos usados nos exemplos (`src/config/constants.py`, `src/controllers/validators.py`, `src/utils/time.py`, `src/utils/logger.js`) estão previstos nas estruturas-alvo de `mvc-guidelines.md`. Os exemplos usam Python/Flask e Node/Express; para outra stack, aplique a mesma ideia com a API equivalente.

Princípios:
- Prefira a **stdlib e o que o framework já traz** (Werkzeug, `crypto` do Node) a novas dependências.
- Preserve o **contrato HTTP** (rotas, chaves do JSON, status de sucesso).
- Uma transformação por vez; rode/importe após cada uma.

| ID | Padrão | Corrige |
|---|---|---|
| P-01 | Queries parametrizadas | AP-01 |
| P-02 | Configuração externalizada | AP-02 |
| P-03 | Decompor God Class em camadas MVC | AP-03 |
| P-04 | Hash de senha seguro | AP-04 |
| P-05 | Serialização segura e logs sem dados sensíveis | AP-05 |
| P-06 | Remover/proteger endpoints perigosos; autenticação real; matriz de acesso por rota | AP-06, AP-10 |
| P-07 | Eliminar N+1 | AP-11 |
| P-08 | Error handler centralizado | AP-12 |
| P-09 | Extrair regra de negócio para controllers/services; efeito inverso no cancelamento (P-09b) | AP-07 |
| P-10 | Callbacks → async/await com transação; exclusão com dependentes (P-10b) | AP-09 |
| P-11 | Injeção de dependência no lugar de estado global | AP-08 |
| P-12 | Modernizar APIs deprecated | AP-14 |
| P-13 | Constantes e enums | AP-16 |
| P-14 | Logging estruturado | AP-17 |
| P-15 | Validação e serialização centralizadas | AP-13, AP-15 |
| P-16 | Limpeza: nomes, imports, estilo | AP-18 |
| P-17 | Serviço de integração externa: mensagem pela API do formato, timeout, falha isolada da requisição | AP-19 |

---

## P-01 — Queries parametrizadas

**Antes (Python):**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
query += " AND (nome LIKE '%" + termo + "%')"
```
**Depois:**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))

clauses, params = ["1=1"], []
if termo:
    clauses.append("(nome LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
if categoria:
    clauses.append("categoria = ?")
    params.append(categoria)
cursor.execute(f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}", params)  # só fragmentos fixos são interpolados
```
**Node:**
```js
// Antes
db.run(`DELETE FROM users WHERE id = ${id}`);
// Depois
await db.run('DELETE FROM users WHERE id = ?', [id]);
```

## P-02 — Configuração externalizada

**Antes:**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
**Depois — `src/config/settings.py`:**
```python
import os
import secrets
import logging

logger = logging.getLogger(__name__)

def _secret_key() -> str:
    key = os.environ.get("SECRET_KEY")
    if not key:
        key = secrets.token_hex(32)  # efêmero: sessões não sobrevivem a restart
        logger.warning("SECRET_KEY não definida; usando chave aleatória temporária.")
    return key

class Settings:
    SECRET_KEY = _secret_key()
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")  # sem default: rotas admin ficam fechadas
    TOKEN_TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", "3600"))
```
**Node — `src/config/index.js`:**
```js
// Antes
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_123", port: 3000 };
// Depois
const config = Object.freeze({
  port: Number(process.env.PORT) || 3000,
  dbPath: process.env.DB_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '', // sem default real
  adminToken: process.env.ADMIN_TOKEN || '',
});
module.exports = config;
```
**Seed com senha literal → senha do ambiente ou gerada:**
```python
# Antes (seed.py)
for name, email, password, role in (("Admin", "admin@exemplo.com", "1234", "admin"), ...):
    user.set_password(password)
# Depois
import os, secrets
SEED_ACCOUNTS = (("Admin", "admin@exemplo.com", "admin", "SEED_ADMIN_PASSWORD"), ...)
generated = []
for name, email, role, env_var in SEED_ACCOUNTS:
    password = os.environ.get(env_var)
    if not password:
        password = secrets.token_urlsafe(12)
        generated.append((email, password))
    user.set_password(password)
...
for email, password in generated:  # só no terminal de quem rodou o seed; nunca em log da app
    print(f"senha gerada para {email}: {password}")
```
Seed embutido no boot da app (sem terminal interativo): senha do ambiente ou aleatória **não exibida**; documente as variáveis `SEED_*` no `.env.example`. Na validação, defina as `SEED_*` para conseguir logar.

Crie `.env.example` listando as variáveis **sem valores reais**. Se o projeto usa `python-dotenv`/`dotenv`, carregue-o no composition root.

## P-03 — Decompor God Class em camadas MVC

**Antes (uma classe `*Manager` monolítica):** abre o banco, cria tabelas, faz seed, registra rotas e implementa checkout/relatório.

**Depois:**
```js
// src/database/connection.js — só conexão
// src/database/schema.js     — CREATE TABLE + seed
// src/models/courseModel.js
const findActiveById = (db, id) => db.get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]);
module.exports = { findActiveById };

// src/controllers/checkoutController.js — fluxo do caso de uso
async function checkout(deps, input) {
  const course = await courseModel.findActiveById(deps.db, input.courseId);
  if (!course) throw new NotFoundError('Curso não encontrado');
  // ... regras, pagamento, transação
}

// src/routes/checkoutRoutes.js — só HTTP
router.post('/api/checkout', async (req, res, next) => {
  try {
    const result = await checkoutController.checkout(deps, mapCheckoutBody(req.body));
    res.status(200).json(result);
  } catch (err) { next(err); }
});

// src/app.js — composition root
const app = express();
app.use(express.json());
app.use(createCheckoutRoutes(deps));
app.use(errorHandler);
```
Python segue a mesma divisão: `models/` (funções/classes de acesso a dados por entidade), `controllers/` (casos de uso), `views/` (Blueprints), `app.py` com `create_app()`.

## P-04 — Hash de senha seguro

**Antes:**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
```js
function badCrypto(pwd) { /* base64 em loop */ }
```
**Depois (Python, Werkzeug já vem com Flask):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd: str) -> None:
    self.password = generate_password_hash(pwd)          # scrypt/pbkdf2 com salt

def check_password(self, pwd: str) -> bool:
    return check_password_hash(self.password, pwd)
```
**Depois (Node, stdlib):**
```js
const crypto = require('crypto');
function hashPassword(pwd) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(pwd, salt, 64).toString('hex');
  return `${salt}:${hash}`;
}
function verifyPassword(pwd, stored) {
  const [salt, hash] = stored.split(':');
  const candidate = crypto.scryptSync(pwd, salt, 64);
  return crypto.timingSafeEqual(candidate, Buffer.from(hash, 'hex'));
}
```
Senhas em texto plano no banco/seed: gere o hash no seed; o login passa a comparar via `check_password_hash`, nunca no `WHERE`.

## P-05 — Serialização segura e logs sem dados sensíveis

**Antes:**
```python
def to_dict(self):
    return {'id': self.id, 'email': self.email, 'password': self.password}
```
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
**Depois:**
```python
def to_dict(self):
    return {'id': self.id, 'name': self.name, 'email': self.email, 'role': self.role}
```
```js
logger.info(`Processando pagamento do cartão final ${card.slice(-4)}`);
```
Endpoints de health devolvem só status/contagens — nunca `secret_key`, caminhos ou flags de debug.

## P-06 — Remover/proteger endpoints perigosos; autenticação real

**Antes:**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])
```
**Depois:** remova a execução de SQL arbitrário (registre a remoção no relatório final). Todas as outras rotas citadas em findings AP-06/AP-10 seguem a matriz de acesso abaixo.

### Matriz de acesso → middlewares

Os níveis e as regras da matriz estão no catálogo (seção "Matriz de acesso"), que a Fase 2 já usou para escrever a *Recommendation*. Aqui fica só a implementação: cada nível vira um middleware, e cada rota da matriz vira uma ação da checklist da Fase 3.

| Nível (catálogo) | Middleware |
|---|---|
| público | nenhum |
| autenticado | `require_auth` (+ conferir que o `<dono>_id` do corpo é o do token, ou admin) |
| dono ou admin | `require_self_or_admin` (campos de privilégio continuam exigindo admin) |
| admin | `require_admin` |

Contrato: com credencial válida, a resposta é igual à da baseline. O login mantém as chaves originais e **acrescenta** `token`. Documente os headers no README/`api.http` e liste tudo em *Contract changes*.

**Python (Flask):**
```python
# src/services/token_service.py — token assinado, sem dependência nova (itsdangerous vem com o Flask)
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from src.config.settings import Settings

def _serializer():
    return URLSafeTimedSerializer(Settings.SECRET_KEY, salt="auth-token")

def emitir(user_id: int, role: str) -> str:
    return _serializer().dumps({"id": user_id, "role": role})

def ler(token: str):
    try:
        return _serializer().loads(token, max_age=Settings.TOKEN_TTL_SECONDS)
    except (BadSignature, SignatureExpired):
        return None

# src/middlewares/auth.py
from functools import wraps
from hmac import compare_digest
from flask import g, request
from src.config.settings import Settings
from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.services import token_service

def _identidade():
    admin_token = request.headers.get("X-Admin-Token", "")
    if Settings.ADMIN_TOKEN and compare_digest(admin_token, Settings.ADMIN_TOKEN):
        return {"id": None, "role": "admin"}
    auth = request.headers.get("Authorization", "")
    return token_service.ler(auth[7:]) if auth.startswith("Bearer ") else None

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.identidade = _identidade()
        if not g.identidade:
            raise UnauthorizedError("Autenticação necessária")
        return fn(*args, **kwargs)
    return wrapper

def require_admin(fn):
    @wraps(fn)
    @require_auth
    def wrapper(*args, **kwargs):
        if g.identidade["role"] != "admin":
            raise ForbiddenError("Acesso restrito a administradores")
        return fn(*args, **kwargs)
    return wrapper

def require_self_or_admin(param: str = "user_id"):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            ident = g.identidade
            if ident["role"] != "admin" and ident["id"] != kwargs[param]:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
    return decorator

# src/views/usuario_routes.py
@bp.route("/usuarios/<int:usuario_id>", methods=["PUT"])
@require_self_or_admin("usuario_id")          # troca de senha/e-mail só pelo dono ou admin
def atualizar_usuario(usuario_id):
    return jsonify(usuario_controller.atualizar(usuario_id, request.get_json(), g.identidade))
# no controller: se "role"/"active" no corpo e identidade não é admin → ForbiddenError
```
**Node (Express):**
```js
// src/middlewares/auth.js
const crypto = require('crypto');
const safeEqual = (a, b) => a.length > 0 && a.length === b.length && crypto.timingSafeEqual(a, b);

module.exports = ({ config, tokenService }) => {
  const identify = (req) => {
    if (safeEqual(Buffer.from(req.get('X-Admin-Token') || ''), Buffer.from(config.adminToken || ''))) {
      return { id: null, role: 'admin' };
    }
    const [scheme, token] = (req.get('Authorization') || '').split(' ');
    return scheme === 'Bearer' ? tokenService.verify(token) : null; // HMAC com crypto.createHmac
  };
  const requireAuth = (req, res, next) => {
    req.identity = identify(req);
    return req.identity ? next() : res.status(401).json({ error: 'Unauthorized' });
  };
  const requireAdmin = (req, res, next) => requireAuth(req, res, () =>
    (req.identity.role === 'admin' ? next() : res.status(403).json({ error: 'Forbidden' })));
  const requireSelfOrAdmin = (param = 'id') => (req, res, next) => requireAuth(req, res, () =>
    (req.identity.role === 'admin' || String(req.identity.id) === req.params[param]
      ? next() : res.status(403).json({ error: 'Forbidden' })));
  return { requireAuth, requireAdmin, requireSelfOrAdmin };
};
```
Token previsível/fabricado (prefixo fixo + id, sem assinatura) → token assinado com HMAC do `SECRET_KEY` (como acima), mantendo a chave `token` na resposta. Mantenha o formato de erro do contrato (`erro`/`error`, JSON ou texto). Adicione `ForbiddenError` (403) ao error handler (P-08).

**Validação:** para cada rota da matriz, (a) o request da baseline com credencial válida tem o mesmo status e as mesmas chaves; (b) sem credencial responde 401; (c) nas rotas "dono ou admin", o token de **outro** usuário recebe 403. Rode também o cenário de Impact do finding, ex.: `PUT /users/1 {"password":"x"}` anônimo → 401, e o login do admin com a senha original continua funcionando.

## P-07 — Eliminar N+1

**Antes (SQL cru):**
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**Depois:**
```python
rows = db.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr    ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id
""", (usuario_id, usuario_id)).fetchall()
# agrupe em Python por p.id para montar o mesmo JSON de antes
```
**ORM (SQLAlchemy):**
```python
# Antes: User.query.get(t.user_id) dentro do loop
tasks = db.session.execute(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).scalars().all()
```
**Contagens por enum:**
```python
# Antes: um .count() por status
counts = dict(db.session.execute(db.select(Task.status, func.count()).group_by(Task.status)).all())
```

## P-08 — Error handler centralizado

**Antes:** `try/except Exception as e: return jsonify({"erro": str(e)}), 500` em cada função.

**Depois (Flask):**
```python
# src/middlewares/error_handler.py
import logging
from flask import jsonify

logger = logging.getLogger(__name__)

class AppError(Exception):
    status_code = 400
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.message = message
        if status_code:
            self.status_code = status_code

class ValidationError(AppError): status_code = 400
class UnauthorizedError(AppError): status_code = 401
class ForbiddenError(AppError): status_code = 403
class NotFoundError(AppError): status_code = 404
class ConflictError(AppError): status_code = 409

def register_error_handlers(app, error_key="erro"):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({error_key: err.message, "sucesso": False}), err.status_code

    @app.errorhandler(404)
    def handle_404(_):
        return jsonify({error_key: "Recurso não encontrado"}), 404

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro não tratado")
        return jsonify({error_key: "Erro interno"}), 500
```
Use a chave de erro do contrato original (`"erro"` ou `"error"`) e o mesmo envelope.

**Express:**
```js
// src/middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  const status = err.statusCode || 500;
  if (status >= 500) console.error(err); // ou logger
  res.status(status).send(status >= 500 ? 'Erro interno' : err.message); // mantenha o formato original (texto/JSON)
};
```

## P-09 — Extrair regra de negócio para controllers/services

**Antes (rota/model com regra):**
```python
def relatorio_vendas():
    ...
    if faturamento > 10000: desconto = faturamento * 0.1
    elif faturamento > 5000: desconto = faturamento * 0.05
```
```python
@app.route('/pedidos', methods=['POST'])
def criar_pedido():
    ...
    print("ENVIANDO EMAIL: ...")
```
**Depois:**
```python
# src/controllers/relatorio_controller.py
from src.config.settings import DISCOUNT_TIERS   # [(10000, 0.10), (5000, 0.05), (1000, 0.02)]

def calcular_desconto(faturamento: float) -> float:
    for limite, taxa in DISCOUNT_TIERS:
        if faturamento > limite:
            return faturamento * taxa
    return 0.0

def relatorio_vendas(db):
    stats = pedido_model.estatisticas(db)      # model só consulta
    desconto = calcular_desconto(stats["faturamento"])
    return {...}

# src/controllers/pedido_controller.py
def criar_pedido(db, notifier, dados):
    validar_pedido(dados)
    resultado = pedido_model.criar(db, dados["usuario_id"], dados["itens"])
    notifier.pedido_criado(resultado["pedido_id"], dados["usuario_id"])
    return resultado
```

### P-09b — Efeito inverso: devolver o estoque no cancelamento

Aplica-se quando o código legado **anuncia** um efeito que não executa (log ou print dizendo "cancelado — repor itens", comentário, `TODO`) ou quando uma operação de desfazer (cancelar, estornar, remover item) não reverte o que a criação fez (estoque, saldo, vagas). O efeito anunciado é requisito: mover o log para um `notification_service` não resolve o finding.

**Antes:**
```python
models.atualizar_status_pedido(pedido_id, novo_status)
if novo_status == "cancelado":
    log("pedido %s cancelado; TODO repor itens no estoque" % pedido_id)
```
**Depois (Python, sqlite3):**
```python
# src/models/pedido_model.py — só persistência, parametrizada
def buscar_status(db, pedido_id):
    row = db.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    return row["status"] if row else None

def itens(db, pedido_id):
    return db.execute("SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ?", (pedido_id,)).fetchall()

def ajustar_estoque(db, produto_id, delta):
    db.execute("UPDATE produtos SET estoque = estoque + ? WHERE id = ?", (delta, produto_id))

# src/controllers/pedido_controller.py — a regra fica aqui
def atualizar_status(db, notifier, pedido_id, novo_status):
    validar_status(novo_status)
    with db:  # transação: status e estoque mudam juntos ou nada muda
        atual = pedido_model.buscar_status(db, pedido_id)
        if atual is None:
            raise NotFoundError("Pedido não encontrado")  # se a baseline devolvia 200, liste em Contract changes
        entrando = novo_status == STATUS_CANCELADO and atual != STATUS_CANCELADO
        saindo = atual == STATUS_CANCELADO and novo_status != STATUS_CANCELADO
        itens = pedido_model.itens(db, pedido_id)
        if saindo:
            validar_estoque_disponivel(db, itens)        # mesma checagem da criação do pedido (400 se faltar)
        for item in itens:
            if entrando:
                pedido_model.ajustar_estoque(db, item["produto_id"], +item["quantidade"])
            elif saindo:
                pedido_model.ajustar_estoque(db, item["produto_id"], -item["quantidade"])
        pedido_model.atualizar_status(db, pedido_id, novo_status)
    notifier.status_alterado(pedido_id, novo_status)   # depois do commit
```
**Regras:**
1. O estoque acompanha a **transição**, não o valor recebido. Entrar em `cancelado` devolve, cancelar de novo não devolve de novo, e sair de `cancelado` baixa outra vez com a mesma validação da criação.
2. Status e estoque mudam na mesma transação (P-10).
3. A notificação vai para um service e é disparada depois do commit; se ela falhar, a resposta continua de sucesso (P-17).
4. Valide com o banco: estoque antes do pedido = E; depois do pedido = E − q; depois de cancelar = E; depois de cancelar de novo = E.

## P-10 — Callbacks → async/await com transação

**Antes:**
```js
db.get(sqlA, [a], (err, x) => {
  db.run(sqlB, [b], function (err) {
    db.run(sqlC, [this.lastID], (err) => { res.json(...) });
  });
});
```
**Depois:**
```js
// src/database/connection.js
const sqlite3 = require('sqlite3');
function open(path) {
  const raw = new sqlite3.Database(path);
  return {
    raw,
    run: (sql, params = []) => new Promise((resolve, reject) =>
      raw.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); })),
    get: (sql, params = []) => new Promise((resolve, reject) =>
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))),
    all: (sql, params = []) => new Promise((resolve, reject) =>
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)))),
    async transaction(work) {
      await this.run('BEGIN');
      try { const r = await work(); await this.run('COMMIT'); return r; }
      catch (e) { await this.run('ROLLBACK'); throw e; }
    },
  };
}

// controller
const enrollmentId = await db.transaction(async () => {
  const { lastID } = await enrollmentModel.create(db, userId, course.id);
  await paymentModel.create(db, lastID, course.price, 'PAID');
  await auditModel.log(db, `Checkout curso ${course.id} por ${userId}`);
  return lastID;
});
```
**Python (sqlite3):** `with conn:` faz commit/rollback automático; com SQLAlchemy, uma única `db.session.commit()` e `rollback()` no handler de erro.

### P-10b — Exclusão com dependentes (sem órfãos)

Aplica-se a todo `DELETE` de um registro "pai" referenciado por outras tabelas (colunas `<pai>_id`, FKs, relacionamentos do ORM), mesmo quando o banco não declara FK. Se o finding recomenda "exclusão em transação", isto é obrigatório — checkout em transação sozinho **não** resolve o finding.

**Antes:**
```js
db.run('DELETE FROM users WHERE id = ?', [id], () => {
  res.send('Usuário removido (registros dependentes não foram tratados).');
});
```
**Depois (Node):**
```js
// model: uma função por tabela, sempre parametrizada
const deleteByUserId = (db, userId) => db.run(
  'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [userId]);

// controller: dependentes primeiro (do neto ao pai), tudo na mesma transação
async function deleteUser({ db }, id) {
  await db.transaction(async () => {
    await paymentModel.deleteByUserId(db, id);
    await enrollmentModel.deleteByUserId(db, id);
    await userModel.deleteById(db, id);
  });
  return 'Usuário e dados associados deletados.';
}
```
**Depois (Python / SQLAlchemy):**
```python
def delete_user(user_id):
    user = _get_or_404(user_id)
    with transaction() as session:      # commit no fim, rollback em qualquer exceção
        Task.delete_for_user(user_id)   # dependentes primeiro
        session.delete(user)
```
**Regras:**
1. Mapeie os dependentes pelo schema (`grep -n "<pai>_id"`) e apague na ordem neto → filho → pai, **dentro de uma única transação**.
2. Se o domínio exige manter o histórico (ex.: financeiro), use soft delete ou anonimização do pai, também em transação — mas nunca deixe linhas apontando para um id que não existe.
3. A resposta descreve o que de fato aconteceu. Mensagem que admitia o defeito ("registros dependentes não foram tratados") é trocada e listada em *Contract changes* (regra 3 do SKILL.md). Status code e tipo do corpo continuam os mesmos.
4. Valide: após o `DELETE`, `SELECT COUNT(*)` nas tabelas dependentes com o id apagado retorna 0.

## P-11 — Injeção de dependência no lugar de estado global

**Antes:**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
```js
let globalCache = {}; let totalRevenue = 0;
module.exports = { globalCache, totalRevenue };
```
**Depois (Flask — conexão por request):**
```python
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```
**Depois (Node — dependências criadas no composition root):**
```js
// src/app.js
function createApp({ db, config, cache = new Map() }) {
  const deps = { db, config, cache };
  const app = express();
  app.use(express.json());
  app.use(createCheckoutRoutes(deps));
  app.use(errorHandler);
  return app;
}
```
Serviços (notificação, pagamento) também são instanciados uma vez no composition root e passados aos controllers; o comportamento deles diante de falhas está no P-17.

## P-12 — Modernizar APIs deprecated

| Antes | Depois |
|---|---|
| `datetime.utcnow()` | `datetime.now(timezone.utc)` (ou helper `utcnow()` em um módulo, se o banco guarda datetime naïve: `datetime.now(timezone.utc).replace(tzinfo=None)`) |
| `Task.query.get(task_id)` | `db.session.get(Task, task_id)` |
| `Task.query.get_or_404(id)` | `db.get_or_404(Task, id)` |
| `type(tags) == list` | `isinstance(tags, list)` |
| `new Buffer(x)` | `Buffer.from(x)` |
| callbacks `sqlite3` | wrapper com Promises (P-10) |
| `var` / `self = this` | `const`/`let` e arrow functions |

**Exemplo:**
```python
# Antes
created_at = db.Column(db.DateTime, default=datetime.utcnow)
task = Task.query.get(task_id)
# Depois
from src.utils.time import utcnow   # def utcnow(): return datetime.now(timezone.utc).replace(tzinfo=None)
created_at = db.Column(db.DateTime, default=utcnow)
task = db.session.get(Task, task_id)
```
Mantenha o formato serializado das datas igual ao original (comparar com a baseline).

## P-13 — Constantes e enums

**Antes:**
```python
if novo_status not in ["pendente", "aprovado", "enviado", "entregue", "cancelado"]:
if len(password) < 4:
```
**Depois:**
```python
# src/config/constants.py
PEDIDO_STATUS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
MIN_PASSWORD_LENGTH = 4
# uso
if novo_status not in PEDIDO_STATUS:
if len(password) < MIN_PASSWORD_LENGTH:
```
Não altere os **valores** das regras (isso mudaria o contrato) — só dê nome a eles. Se uma regra é insegura (ex.: senha mínima de 4), registre no relatório como recomendação.

## P-14 — Logging estruturado

**Antes:**
```python
print("ERRO: " + str(e))
print("ENVIANDO EMAIL: Pedido " + str(pid))
```
**Depois:**
```python
import logging
logger = logging.getLogger(__name__)

logger.exception("Falha ao criar pedido")
logger.info("Notificação de pedido %s enfileirada", pid)
```
Configure o logging uma vez no composition root (`logging.basicConfig(level=...)`). Node: um `src/utils/logger.js` mínimo sobre `console` com nível, ou a lib já presente no projeto.

## P-15 — Validação e serialização centralizadas

**Antes:** mesmas checagens copiadas em `criar_produto` e `atualizar_produto`; o mesmo dict de `Task` montado em 4 rotas; cálculo de "overdue" repetido.

**Depois:**
```python
# src/controllers/validators.py
def validar_produto(dados):
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, msg in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(msg)
    ...
    return ProdutoInput(...)

# models/task.py — uma única fonte de verdade
def to_dict(self, include_relations=False):
    data = {..., "overdue": self.is_overdue()}
    if include_relations:
        data["user_name"] = self.user.name if self.user else None
    return data
```
Mantenha as **mensagens de erro e a ordem das checagens** originais para não mudar respostas.

## P-16 — Limpeza: nomes, imports, estilo

**Antes:**
```js
let u = req.body.nm; let e = req.body.em; let cc = req.body.card;
```
```python
import os, sys, json, datetime   # só datetime é usado
def is_admin(self):
    if self.role == 'admin':
        return True
    else:
        return False
```
**Depois:**
```js
const { nm: name, em: email, card } = req.body; // nomes internos claros; contrato externo (nm/em) preservado
```
```python
from datetime import datetime
def is_admin(self) -> bool:
    return self.role == "admin"
```
Remova arquivos legados substituídos (ex.: o `controllers.py` monolítico antigo, a classe `*Manager`, um `utils.js` genérico) depois que nada mais os importa.

## P-17 — Serviço de integração externa (e-mail, webhook, gateway)

Vale para toda integração do inventário da Fase 1 que a refatoração mantém, corrige ou passa a chamar. Regras:

1. **A mensagem é montada pela API do formato**, nunca por concatenação: `email.message.EmailMessage` + `send_message` (Python), `JSON.stringify` + `Content-Type` (HTTP), a API da lib de e-mail já presente (Node). Assim acentos e outros caracteres fora do ASCII são codificados (RFC 2047 no assunto, `charset=utf-8` no corpo) e `\n` vindo do usuário não injeta cabeçalhos.
2. **Tudo vem da config:** host, porta, usuário, senha, remetente (`SMTP_FROM`), uso de TLS (`SMTP_STARTTLS`) e timeout. TLS com verificação de certificado (`ssl.create_default_context()`).
3. **Toda chamada de rede tem timeout.**
4. **Efeito colateral depois do commit nunca derruba a requisição.** O service captura **qualquer** exceção na fronteira (`except Exception` aqui é o correto; veja a exceção no AP-12), registra com `logger.exception` e devolve `False`. A rota responde o mesmo status de sucesso, sem gravar de novo.
5. **Integração que é a própria operação** (cobrar antes de matricular, reservar estoque externo) segue o caminho inverso: é chamada **antes** do commit; se falhar, o controller lança erro de domínio (ex.: `PaymentGatewayError` → 502) e nada é gravado.

**Antes:**
```python
def send_email(self, to, subject, body):
    with smtplib.SMTP(self.host, self.port) as server:             # sem timeout
        server.starttls()
        server.login(self.user, self.password)
        server.sendmail(self.user, to, f"Subject: {subject}\n\n{body}")  # str → só ASCII

# controller
db.session.commit()
notifier.notify_assigned(user, item)  # assunto com acento → UnicodeEncodeError → 500 com o registro já gravado
```
**Depois (Python, stdlib):**
```python
# services/notification_service.py
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host="", port=587, user="", password="", sender="", starttls=True, timeout=10):
        self.host, self.port, self.user, self.password = host, port, user, password
        self.sender = sender or user
        self.starttls, self.timeout = starttls, timeout

    @classmethod
    def from_config(cls, config):
        return cls(config["SMTP_HOST"], config["SMTP_PORT"], config["SMTP_USER"], config["SMTP_PASSWORD"],
                   config["SMTP_FROM"], config["SMTP_STARTTLS"], config["SMTP_TIMEOUT"])

    def _build_message(self, to, subject, body):
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = to
        msg["Subject"] = " ".join(subject.split())  # título do usuário pode trazer \n
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()
        msg.set_content(body)                       # text/plain; charset=utf-8
        return msg

    def send_email(self, to, subject, body) -> bool:
        """Nunca lança: o envio é efeito colateral e a operação principal já foi gravada."""
        if not self.host:
            logger.info("SMTP não configurado; e-mail para %s não enviado", to)
            return False
        try:
            msg = self._build_message(to, subject, body)
            with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                if self.starttls:
                    server.starttls(context=ssl.create_default_context())
                if self.user:
                    server.login(self.user, self.password)
                server.send_message(msg)
        except Exception:  # fronteira da integração: qualquer falha vira log, nunca 500
            logger.exception("Falha ao enviar e-mail para %s", to)
            return False
        logger.info("E-mail enviado para %s", to)
        return True
```
```python
# config/settings.py (P-02)
"SMTP_FROM": os.environ.get("SMTP_FROM", ""),
"SMTP_STARTTLS": os.environ.get("SMTP_STARTTLS", "1") == "1",
"SMTP_TIMEOUT": float(os.environ.get("SMTP_TIMEOUT", "10")),
```
O controller continua igual: `db.session.commit()` e depois `notifier.notify_assigned(user, item)`, que agora não lança.

**Depois (Node, HTTP com `fetch` nativo):**
```js
// Antes: await fetch(url, { method: 'POST', body: '{"pedido":' + id + '}' });  // JSON à mão, sem timeout
async function sendWebhook({ url, timeoutMs, logger }, event) {
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify(event),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) throw new Error(`webhook respondeu ${res.status}`);
    return true;
  } catch (err) {  // fronteira da integração
    logger.error(`Falha ao enviar webhook ${event.type}: ${err.message}`);
    return false;
  }
}
```
E-mail em Node: use a lib que o projeto já tem (ex.: `transporter.sendMail({ from, to, subject, text })` do nodemailer, que codifica UTF-8) dentro do mesmo `try/catch` de fronteira.

**Como validar (SKILL.md §3.4.6).** Suba um fake local do protocolo **fora do projeto** e aponte a app para ele pelo ambiente. Para SMTP, com Python disponível:
```bash
FAKE=$(mktemp -d)                                     # fora do projeto
python3 -m venv "$FAKE/venv" && "$FAKE/venv/bin/pip" install -q aiosmtpd
# Maildir: não crie "$FAKE/mail" antes; o handler cria
setsid "$FAKE/venv/bin/python" -m aiosmtpd -n -l 127.0.0.1:2525 -c aiosmtpd.handlers.Mailbox "$FAKE/mail" > "$FAKE/smtp.log" 2>&1 & echo $!
SMTP_HOST=127.0.0.1 SMTP_PORT=2525 SMTP_STARTTLS=0 SMTP_FROM=noreply@localhost <comando de start>
# ... dispare a rota que envia (ex.: POST /<recurso> com <dono>_id) e leia o que chegou, já decodificado:
python3 -c 'import mailbox,email,email.policy,sys
box=mailbox.Maildir(sys.argv[1],create=False)
for k in box.keys():
    m=email.message_from_bytes(box.get_bytes(k),policy=email.policy.default)
    print(m["From"],"->",m["To"],"|",m["Subject"],"|",m.get_content().splitlines()[0])' "$FAKE/mail"
```
Para exercitar também o STARTTLS: gere um certificado com SAN (`openssl req -x509 -newkey rsa:2048 -nodes -keyout "$FAKE/key.pem" -out "$FAKE/cert.pem" -days 1 -subj /CN=localhost -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"`), suba o fake com `--tlscert "$FAKE/cert.pem" --tlskey "$FAKE/key.pem"` e a app com `SMTP_HOST=localhost SMTP_STARTTLS=1 SSL_CERT_FILE="$FAKE/cert.pem"` (Node: `NODE_EXTRA_CA_CERTS`). Para HTTP (webhook/gateway), um stub de poucas linhas com `http.server` ou `node:http` que grave método, cabeçalhos e corpo recebidos.

---

## Em que passo da Fase 3 entra cada padrão

A ordem de execução é **só** a do SKILL.md §3.3. Este mapa diz onde cada padrão é aplicado dentro dela:

| Passo do SKILL.md §3.3 | Padrões |
|---|---|
| 1. Config | P-02 |
| 2. Camada de dados | P-11 (conexão/deps), P-01, P-04, P-05, P-07, P-10, P-10b |
| 3. Controllers e services | P-09, P-09b, P-15, P-17 |
| 4. Views/Routes | P-03 (rotas finas) |
| 5. Middlewares | P-08, P-06 |
| 6. Entry point / composition root | P-03 (composition root), P-11 (injeção) |
| 7. Modernização e limpeza | P-12, P-13, P-14, P-16 |
