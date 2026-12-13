"""Persistência de produtos (queries parametrizadas)."""
import sqlite3

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
_SELECT = f"SELECT {', '.join(CAMPOS)} FROM produtos"


def to_dict(row: sqlite3.Row) -> dict:
    return {campo: row[campo] for campo in CAMPOS}


def listar(db) -> list[dict]:
    return [to_dict(r) for r in db.execute(_SELECT).fetchall()]


def buscar_por_id(db, produto_id: int) -> dict | None:
    row = db.execute(f"{_SELECT} WHERE id = ?", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_ids(db, produto_ids) -> dict[int, dict]:
    ids = list(set(produto_ids))
    if not ids:
        return {}
    placeholders = ", ".join("?" for _ in ids)
    rows = db.execute(f"{_SELECT} WHERE id IN ({placeholders})", ids).fetchall()
    return {r["id"]: to_dict(r) for r in rows}


def buscar(db, termo=None, categoria=None, preco_min=None, preco_max=None) -> list[dict]:
    clausulas, params = [], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    where = " WHERE " + " AND ".join(clausulas) if clausulas else ""
    return [to_dict(r) for r in db.execute(_SELECT + where, params).fetchall()]


def criar(db, nome, descricao, preco, estoque, categoria) -> int:
    cur = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    return cur.lastrowid


def atualizar(db, produto_id, nome, descricao, preco, estoque, categoria) -> None:
    db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )


def deletar(db, produto_id: int) -> None:
    db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def baixar_estoque(db, produto_id: int, quantidade: int) -> bool:
    """Decremento atômico: só baixa se houver estoque suficiente."""
    cur = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    return cur.rowcount == 1


def contar(db) -> int:
    return db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
