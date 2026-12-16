"""Persistência de pedidos e itens. Sem regra de negócio: o fluxo fica no pedido_controller."""

_SELECT_PEDIDOS_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows):
    pedidos = {}
    for r in rows:
        pedido = pedidos.get(r["id"])
        if pedido is None:
            pedido = pedidos[r["id"]] = {
                "id": r["id"],
                "usuario_id": r["usuario_id"],
                "status": r["status"],
                "total": r["total"],
                "criado_em": r["criado_em"],
                "itens": [],
            }
        if r["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": r["produto_id"],
                "produto_nome": r["produto_nome"] if r["produto_nome"] is not None else "Desconhecido",
                "quantidade": r["quantidade"],
                "preco_unitario": r["preco_unitario"],
            })
    return list(pedidos.values())


def listar(db):
    return _agrupar(db.execute(_SELECT_PEDIDOS_COM_ITENS + " ORDER BY p.id, i.id").fetchall())


def listar_por_usuario(db, usuario_id):
    sql = _SELECT_PEDIDOS_COM_ITENS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id"
    return _agrupar(db.execute(sql, (usuario_id,)).fetchall())


def inserir(db, usuario_id, total, status):
    cur = db.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
        (usuario_id, status, total),
    )
    return cur.lastrowid


def inserir_item(db, pedido_id, produto_id, quantidade, preco_unitario):
    db.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def buscar_status(db, pedido_id):
    row = db.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    return row["status"] if row else None


def itens(db, pedido_id):
    return db.execute(
        "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ? ORDER BY id", (pedido_id,)
    ).fetchall()


def atualizar_status(db, pedido_id, status):
    return db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)).rowcount


def estatisticas(db):
    total, faturamento = db.execute("SELECT COUNT(*), COALESCE(SUM(total), 0) FROM pedidos").fetchone()
    por_status = dict(db.execute("SELECT status, COUNT(*) FROM pedidos GROUP BY status").fetchall())
    return {"total_pedidos": total, "faturamento": faturamento, "por_status": por_status}


def contar(db):
    return db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
