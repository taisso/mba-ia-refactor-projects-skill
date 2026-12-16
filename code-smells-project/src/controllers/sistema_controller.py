"""Casos de uso de sistema: índice, health check e reset do banco."""
import logging

from src.config.constants import API_VERSION
from src import database
from src.models import pedido_model, produto_model, usuario_model

logger = logging.getLogger(__name__)


def indice():
    return {
        "mensagem": "Bem-vindo à API da Loja",
        "versao": API_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    }


def health(db, ambiente):
    database.ping(db)
    return {
        "status": "ok",
        "database": "connected",
        "counts": {
            "produtos": produto_model.contar(db),
            "usuarios": usuario_model.contar(db),
            "pedidos": pedido_model.contar(db),
        },
        "versao": API_VERSION,
        "ambiente": ambiente,
    }


def resetar_banco(db):
    database.limpar_tudo(db)
    logger.warning("Banco de dados resetado")
