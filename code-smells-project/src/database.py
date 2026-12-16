"""Conexão SQLite por request, transações explícitas, schema e seed."""
import logging
import secrets
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

from src.services import password_service

logger = logging.getLogger(__name__)

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

PRODUTOS_SEED = [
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

USUARIOS_SEED = [
    ("Admin", "admin@loja.com", "admin"),
    ("João Silva", "joao@email.com", "cliente"),
    ("Maria Santos", "maria@email.com", "cliente"),
]


def connect(path):
    # isolation_level=None: autocommit por instrução; operações multi-etapa usam transaction().
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    """Conexão do request atual (uma por request, fechada no teardown)."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction(db):
    """BEGIN IMMEDIATE ... COMMIT; ROLLBACK em qualquer exceção."""
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")


def ping(db):
    db.execute("SELECT 1")


def limpar_tudo(db):
    """Remove todos os dados (filhos antes dos pais). Usado pelo reset administrativo."""
    with transaction(db):
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")


def init_app(app):
    app.teardown_appcontext(close_db)
    conn = connect(app.config["DATABASE_PATH"])
    try:
        with transaction(conn):
            for ddl in SCHEMA:
                conn.execute(ddl)
            _seed(conn, app.config["SEED_PASSWORDS"])
            _migrar_senhas_legadas(conn)
    finally:
        conn.close()


def _seed(conn, seed_passwords):
    if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    conn.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_SEED,
    )
    usuarios = []
    for nome, email, tipo in USUARIOS_SEED:
        senha = seed_passwords.get(email)
        if not senha:
            senha = secrets.token_urlsafe(16)
            logger.warning("Senha de seed para %s não configurada; gerada senha aleatória (defina no .env).", email)
        usuarios.append((nome, email, password_service.gerar_hash(senha), tipo))
    conn.executemany("INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)", usuarios)


def _migrar_senhas_legadas(conn):
    """Converte senhas gravadas em texto puro por versões antigas da API."""
    rows = conn.execute("SELECT id, senha FROM usuarios").fetchall()
    legadas = [(password_service.gerar_hash(r["senha"] or ""), r["id"]) for r in rows if not password_service.is_hash(r["senha"])]
    if legadas:
        conn.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
        logger.info("%d senha(s) legada(s) convertida(s) para hash.", len(legadas))
