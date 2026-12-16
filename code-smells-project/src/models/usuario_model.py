"""Persistência de usuários. A serialização nunca inclui a senha."""

_CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")


def to_dict(row):
    return {campo: row[campo] for campo in _CAMPOS_PUBLICOS}


def to_login_dict(row):
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def listar(db):
    return [to_dict(r) for r in db.execute("SELECT * FROM usuarios ORDER BY id").fetchall()]


def buscar_por_id(db, usuario_id):
    row = db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_email(db, email):
    """Retorna a linha completa (com hash), para uso interno do login."""
    return db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()


def existe(db, usuario_id):
    return db.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is not None


def criar(db, nome, email, senha_hash, tipo):
    cur = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    return cur.lastrowid


def contar(db):
    return db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
