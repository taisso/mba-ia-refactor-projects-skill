"""Conexão SQLite por request, schema, seed e transações."""
import logging
import secrets
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

from src.services.password_service import hash_password, is_hashed

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    descricao TEXT,
    preco REAL,
    estoque INTEGER,
    categoria TEXT,
    ativo INTEGER DEFAULT 1,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT,
    senha TEXT,
    tipo TEXT DEFAULT 'cliente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER,
    status TEXT DEFAULT 'pendente',
    total REAL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS itens_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER,
    produto_id INTEGER,
    quantidade INTEGER,
    preco_unitario REAL
);
CREATE INDEX IF NOT EXISTS idx_itens_pedido_pedido ON itens_pedido (pedido_id);
CREATE INDEX IF NOT EXISTS idx_pedidos_usuario ON pedidos (usuario_id);
"""

SEED_PRODUTOS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# Clientes de demonstração (dados de exemplo documentados no README); a senha do admin vem do ambiente.
SEED_CLIENTES_DEMO = [
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def close_db(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(db: sqlite3.Connection):
    """Commit ao final do bloco; rollback em qualquer exceção."""
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def limpar_tabelas(db: sqlite3.Connection) -> None:
    for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
        db.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada externa


def _seed(db: sqlite3.Connection, admin_password: str) -> None:
    if db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    db.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        SEED_PRODUTOS,
    )
    if not admin_password:
        admin_password = secrets.token_urlsafe(16)
        logger.warning("SEED_ADMIN_PASSWORD não definida; senha aleatória gerada para admin@loja.com.")
    usuarios = [("Admin", "admin@loja.com", admin_password, "admin"), *SEED_CLIENTES_DEMO]
    db.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, hash_password(senha), tipo) for nome, email, senha, tipo in usuarios],
    )


def _migrar_senhas_em_texto(db: sqlite3.Connection) -> None:
    """Bancos criados pela versão legada guardam senha em texto puro: converte para hash."""
    rows = db.execute("SELECT id, senha FROM usuarios").fetchall()
    pendentes = [(hash_password(r["senha"]), r["id"]) for r in rows if r["senha"] and not is_hashed(r["senha"])]
    if pendentes:
        db.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", pendentes)
        logger.warning("%d senha(s) em texto puro convertidas para hash.", len(pendentes))


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        with transaction(db):
            _seed(db, app.config["SEED_ADMIN_PASSWORD"])
            _migrar_senhas_em_texto(db)
