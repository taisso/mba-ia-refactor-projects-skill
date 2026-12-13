"""Tratamento de erros centralizado: corpo padrão {"erro": <mensagem>, "sucesso": false}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

logger = logging.getLogger(__name__)


def _erro(mensagem: str, status: int):
    return jsonify({"erro": mensagem, "sucesso": False}), status


def register_error_handlers(app) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return _erro(err.message, err.status_code)

    @app.errorhandler(404)
    def handle_not_found(_err):
        return _erro("Recurso não encontrado", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return _erro("Método não permitido", 405)

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        return _erro(err.description or err.name, err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected(_err: Exception):
        logger.exception("Erro não tratado")
        return _erro("Erro interno", 500)
