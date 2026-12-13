"""Health check e operações administrativas."""
import logging

from src.config.constants import API_VERSAO
from src.database import limpar_tabelas, transaction
from src.models import pedido_model, produto_model, usuario_model

logger = logging.getLogger(__name__)


def health(db, ambiente: str) -> dict:
    return {
        "status": "ok",
        "database": "connected",
        "counts": {
            "produtos": produto_model.contar(db),
            "usuarios": usuario_model.contar(db),
            "pedidos": pedido_model.contar(db),
        },
        "versao": API_VERSAO,
        "ambiente": ambiente,
    }


def resetar_banco(db) -> None:
    with transaction(db):
        limpar_tabelas(db)
    logger.warning("Banco de dados resetado via /admin/reset-db")
