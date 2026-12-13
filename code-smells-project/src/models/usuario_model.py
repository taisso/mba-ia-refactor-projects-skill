"""Persistência de usuários. A senha (hash) nunca sai deste módulo via to_dict."""
import sqlite3

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
_SELECT = f"SELECT {', '.join(CAMPOS_PUBLICOS)} FROM usuarios"


def to_dict(row: sqlite3.Row) -> dict:
    return {campo: row[campo] for campo in CAMPOS_PUBLICOS}


def listar(db) -> list[dict]:
    return [to_dict(r) for r in db.execute(_SELECT).fetchall()]


def buscar_por_id(db, usuario_id: int) -> dict | None:
    row = db.execute(f"{_SELECT} WHERE id = ?", (usuario_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_credenciais_por_email(db, email: str) -> list[sqlite3.Row]:
    """Uso interno da autenticação: inclui o hash da senha."""
    return db.execute(
        "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
    ).fetchall()


def criar(db, nome: str, email: str, senha_hash: str, tipo: str) -> int:
    cur = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    return cur.lastrowid


def contar(db) -> int:
    return db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
