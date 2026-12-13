"""Casos de uso de pedidos: estoque, total e transação ficam aqui."""
from src.config.constants import PEDIDO_STATUS, STATUS_PENDENTE
from src.controllers.validators import validar_pedido
from src.database import transaction
from src.errors import NotFoundError, ValidationError
from src.models import pedido_model, produto_model


def criar(db, notifier, dados) -> dict:
    usuario_id, itens = validar_pedido(dados)
    produtos = produto_model.buscar_por_ids(db, [item["produto_id"] for item in itens])

    total = 0
    for item in itens:
        produto = produtos.get(item["produto_id"])
        if produto is None:
            raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado")
        if produto["estoque"] < item["quantidade"]:
            raise ValidationError("Estoque insuficiente para " + produto["nome"])
        total = total + (produto["preco"] * item["quantidade"])

    with transaction(db):
        pedido_id = pedido_model.criar(db, usuario_id, STATUS_PENDENTE, total)
        for item in itens:
            produto = produtos[item["produto_id"]]
            pedido_model.adicionar_item(db, pedido_id, item["produto_id"], item["quantidade"], produto["preco"])
            if not produto_model.baixar_estoque(db, item["produto_id"], item["quantidade"]):
                raise ValidationError("Estoque insuficiente para " + produto["nome"])

    notifier.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def listar_todos(db) -> list[dict]:
    return pedido_model.listar(db)


def listar_por_usuario(db, usuario_id: int) -> list[dict]:
    return pedido_model.listar(db, usuario_id=usuario_id)


def atualizar_status(db, notifier, pedido_id: int, dados) -> None:
    novo_status = dados.get("status", "") if isinstance(dados, dict) else ""
    if novo_status not in PEDIDO_STATUS:
        raise ValidationError("Status inválido")
    if not pedido_model.existe(db, pedido_id):
        raise NotFoundError("Pedido não encontrado")

    with transaction(db):
        pedido_model.atualizar_status(db, pedido_id, novo_status)
    notifier.status_alterado(pedido_id, novo_status)
