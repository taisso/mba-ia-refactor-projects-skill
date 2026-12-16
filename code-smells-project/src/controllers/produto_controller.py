"""Casos de uso de produtos."""
import logging

from src.controllers.validators import validar_produto
from src.database import transaction
from src.errors import NotFoundError, ValidationError
from src.models import produto_model

logger = logging.getLogger(__name__)


def listar(db):
    return produto_model.listar(db)


def buscar(db, termo, categoria, preco_min, preco_max):
    try:
        preco_min = float(preco_min) if preco_min else None
        preco_max = float(preco_max) if preco_max else None
    except ValueError:
        raise ValidationError("preco_min e preco_max devem ser numéricos")
    return produto_model.buscar(db, termo, categoria, preco_min, preco_max)


def obter(db, produto_id):
    produto = produto_model.buscar_por_id(db, produto_id)
    if not produto:
        raise NotFoundError("Produto não encontrado")
    return produto


def criar(db, dados):
    produto = validar_produto(dados)
    produto_id = produto_model.criar(db, **produto)
    logger.info("Produto criado com ID %s", produto_id)
    return produto_id


def atualizar(db, produto_id, dados):
    obter(db, produto_id)  # 404 antes da validação, como no contrato original
    produto = validar_produto(dados)
    produto_model.atualizar(db, produto_id, **produto)


def deletar(db, produto_id):
    """Produto já vendido é desativado (preserva o histórico de pedidos); sem vendas, é removido."""
    with transaction(db):
        if not produto_model.buscar_por_id(db, produto_id):
            raise NotFoundError("Produto não encontrado")
        if produto_model.possui_vendas(db, produto_id):
            produto_model.desativar(db, produto_id)
            logger.info("Produto %s desativado (possui pedidos)", produto_id)
        else:
            produto_model.remover(db, produto_id)
            logger.info("Produto %s removido", produto_id)
