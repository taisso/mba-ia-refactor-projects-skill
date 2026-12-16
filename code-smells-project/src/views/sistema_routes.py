"""Rotas de sistema: índice, health check e reset administrativo.

POST /admin/query (execução de SQL arbitrário) foi removido intencionalmente.
"""
from flask import Blueprint, current_app, jsonify

from src.controllers import sistema_controller
from src.database import get_db
from src.middlewares.auth import require_admin

bp = Blueprint("sistema", __name__)


@bp.get("/")
def index():
    return jsonify(sistema_controller.indice())


@bp.get("/health")
def health_check():
    return jsonify(sistema_controller.health(get_db(), current_app.config["APP_ENV"])), 200


@bp.post("/admin/reset-db")
@require_admin
def reset_database():
    sistema_controller.resetar_banco(get_db())
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
