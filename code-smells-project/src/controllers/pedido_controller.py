"""Casos de uso de pedidos: checkout transacional e transições de status com estoque."""
import logging

from src.config.constants import STATUS_CANCELADO, STATUS_PENDENTE, TIPO_ADMIN
from src.controllers.validators import validar_pedido, validar_status
from src.database import transaction
from src.errors import ForbiddenError, NotFoundError, ValidationError
from src.models import pedido_model, produto_model, usuario_model

logger = logging.getLogger(__name__)


def _produto_vendavel(db, produto_id):
    produto = produto_model.buscar_por_id(db, produto_id)
    if produto is None:
        raise ValidationError("Produto " + str(produto_id) + " não encontrado")
    return produto


def _baixar_estoque(db, itens):
    for item in itens:
        if not produto_model.baixar_estoque(db, item["produto_id"], item["quantidade"]):
            nome = _produto_vendavel(db, item["produto_id"])["nome"]
            raise ValidationError("Estoque insuficiente para " + nome)


def criar(db, notifier, identidade, dados):
    usuario_id, itens = validar_pedido(dados)
    if identidade["tipo"] != TIPO_ADMIN and identidade["id"] != usuario_id:
        raise ForbiddenError("Acesso negado")

    with transaction(db):
        if not usuario_model.existe(db, usuario_id):
            raise NotFoundError("Usuário não encontrado")
        total = 0
        precos = {}
        for item in itens:
            produto = _produto_vendavel(db, item["produto_id"])
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"])
            precos[item["produto_id"]] = produto["preco"]
            total = total + (produto["preco"] * item["quantidade"])

        pedido_id = pedido_model.inserir(db, usuario_id, total, STATUS_PENDENTE)
        for item in itens:
            pedido_model.inserir_item(db, pedido_id, item["produto_id"], item["quantidade"], precos[item["produto_id"]])
        # Baixa condicional: se outro pedido consumiu o estoque, tudo é desfeito (ROLLBACK).
        _baixar_estoque(db, itens)

    notifier.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def listar(db):
    return pedido_model.listar(db)


def listar_por_usuario(db, usuario_id):
    return pedido_model.listar_por_usuario(db, usuario_id)


def atualizar_status(db, notifier, pedido_id, dados):
    novo_status = validar_status(dados)
    with transaction(db):
        atual = pedido_model.buscar_status(db, pedido_id)
        if atual is None:
            raise NotFoundError("Pedido não encontrado")
        entrando_cancelado = novo_status == STATUS_CANCELADO and atual != STATUS_CANCELADO
        saindo_cancelado = atual == STATUS_CANCELADO and novo_status != STATUS_CANCELADO
        itens = pedido_model.itens(db, pedido_id)
        if entrando_cancelado:
            for item in itens:
                produto_model.devolver_estoque(db, item["produto_id"], item["quantidade"])
        elif saindo_cancelado:
            _baixar_estoque(db, itens)
        pedido_model.atualizar_status(db, pedido_id, novo_status)
    notifier.status_alterado(pedido_id, novo_status)
