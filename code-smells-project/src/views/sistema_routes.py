from flask import Blueprint, current_app, jsonify

from src.config.constants import API_VERSAO
from src.controllers import sistema_controller
from src.database import get_db
from src.middlewares.auth import require_admin

bp = Blueprint("sistema", __name__)


@bp.get("/")
def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": API_VERSAO,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


@bp.get("/health")
def health_check():
    return jsonify(sistema_controller.health(get_db(), current_app.config["AMBIENTE"])), 200


@bp.post("/admin/reset-db")
@require_admin
def reset_database():
    sistema_controller.resetar_banco(get_db())
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
