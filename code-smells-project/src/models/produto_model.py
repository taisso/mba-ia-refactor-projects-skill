"""Persistência de produtos. Produtos com ativo = 0 foram excluídos logicamente e não aparecem no catálogo."""

_CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def to_dict(row):
    return {campo: row[campo] for campo in _CAMPOS}


def listar(db):
    rows = db.execute("SELECT * FROM produtos WHERE ativo = 1 ORDER BY id").fetchall()
    return [to_dict(r) for r in rows]


def buscar_por_id(db, produto_id):
    row = db.execute("SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar(db, termo=None, categoria=None, preco_min=None, preco_max=None):
    clausulas, params = ["ativo = 1"], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    # Só fragmentos fixos são interpolados; valores vão em params.
    sql = "SELECT * FROM produtos WHERE " + " AND ".join(clausulas) + " ORDER BY id"
    return [to_dict(r) for r in db.execute(sql, params).fetchall()]


def criar(db, nome, descricao, preco, estoque, categoria):
    cur = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    return cur.lastrowid


def atualizar(db, produto_id, nome, descricao, preco, estoque, categoria):
    cur = db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ? AND ativo = 1",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )
    return cur.rowcount


def possui_vendas(db, produto_id):
    return db.execute("SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)).fetchone() is not None


def desativar(db, produto_id):
    return db.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,)).rowcount


def remover(db, produto_id):
    return db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,)).rowcount


def baixar_estoque(db, produto_id, quantidade):
    """Baixa condicional: só decrementa se houver estoque. Retorna False se não havia."""
    cur = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    return cur.rowcount == 1


def devolver_estoque(db, produto_id, quantidade):
    db.execute("UPDATE produtos SET estoque = estoque + ? WHERE id = ?", (quantidade, produto_id))


def contar(db):
    return db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
