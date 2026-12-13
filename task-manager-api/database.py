import logging
from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from errors import AppError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


@contextmanager
def transaction(error_message: str):
    """Unidade de trabalho: commit no fim do bloco, rollback e erro 500 padronizado em falha."""
    try:
        yield db.session
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        logger.exception(error_message)
        raise AppError(error_message, 500)


def save_changes(error_message: str) -> None:
    """Confirma as alterações pendentes nos objetos já carregados na sessão."""
    with transaction(error_message):
        pass
