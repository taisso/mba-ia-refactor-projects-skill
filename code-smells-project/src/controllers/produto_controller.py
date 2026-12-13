"""Casos de uso de produtos."""
import logging

from src.controllers.validators import parse_float_opcional, validar_produto
from src.database import transaction
from src.errors import NotFoundError
from src.models import produto_model

logger = logging.getLogger(__name__)


def listar(db) -> list[dict]:
    return produto_model.listar(db)


def buscar(db, termo: str = "", categoria=None, preco_min=None, preco_max=None) -> list[dict]:
    return produto_model.buscar(
        db,
        termo=termo,
        categoria=categoria,
        preco_min=parse_float_opcional(preco_min, "preco_min"),
        preco_max=parse_float_opcional(preco_max, "preco_max"),
    )


def obter(db, produto_id: int) -> dict:
    produto = produto_model.buscar_por_id(db, produto_id)
    if not produto:
        raise NotFoundError("Produto não encontrado")
    return produto


def criar(db, dados) -> int:
    produto = validar_produto(dados)
    with transaction(db):
        produto_id = produto_model.criar(db, **produto)
    logger.info("Produto criado com ID %s", produto_id)
    return produto_id


def atualizar(db, produto_id: int, dados) -> None:
    obter(db, produto_id)
    produto = validar_produto(dados)
    with transaction(db):
        produto_model.atualizar(db, produto_id, **produto)


def deletar(db, produto_id: int) -> None:
    obter(db, produto_id)
    with transaction(db):
        produto_model.deletar(db, produto_id)
    logger.info("Produto %s deletado", produto_id)
