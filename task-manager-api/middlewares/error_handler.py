"""Tratamento de erros centralizado: corpo padrão {"error": <mensagem>} (chave do contrato original)."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from errors import AppError

logger = logging.getLogger(__name__)


def _error(message, status):
    return jsonify({'error': message}), status


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return _error(err.message, err.status_code)

    @app.errorhandler(404)
    def handle_not_found(_err):
        return _error('Recurso não encontrado', 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return _error('Método não permitido', 405)

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return _error(err.description or err.name, err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected(_err):
        db.session.rollback()
        logger.exception('Erro não tratado')
        return _error('Erro interno', 500)
