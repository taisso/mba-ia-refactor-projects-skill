"""Persistência de pedidos e itens (sem N+1)."""

_SELECT_PEDIDOS_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def listar(db, usuario_id: int | None = None) -> list[dict]:
    sql, params = _SELECT_PEDIDOS_COM_ITENS, ()
    if usuario_id is not None:
        sql += " WHERE p.usuario_id = ?"
        params = (usuario_id,)
    sql += " ORDER BY p.id, i.id"

    pedidos: dict[int, dict] = {}
    for row in db.execute(sql, params).fetchall():
        pedido = pedidos.get(row["id"])
        if pedido is None:
            pedido = pedidos[row["id"]] = {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] if row["produto_nome"] is not None else "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def existe(db, pedido_id: int) -> bool:
    return db.execute("SELECT 1 FROM pedidos WHERE id = ?", (pedido_id,)).fetchone() is not None


def criar(db, usuario_id: int, status: str, total: float) -> int:
    cur = db.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)", (usuario_id, status, total)
    )
    return cur.lastrowid


def adicionar_item(db, pedido_id: int, produto_id: int, quantidade: int, preco_unitario: float) -> None:
    db.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def atualizar_status(db, pedido_id: int, status: str) -> None:
    db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))


def estatisticas(db) -> dict:
    total_pedidos, faturamento = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(total), 0) FROM pedidos"
    ).fetchone()
    por_status = dict(db.execute("SELECT status, COUNT(*) FROM pedidos GROUP BY status").fetchall())
    return {"total_pedidos": total_pedidos, "faturamento": faturamento, "por_status": por_status}


def contar(db) -> int:
    return db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
