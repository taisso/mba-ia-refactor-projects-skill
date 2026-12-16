"""Rotas HTTP de pedidos."""
from flask import Blueprint, current_app, g, jsonify, request

from src.controllers import pedido_controller
from src.database import get_db
from src.middlewares.auth import require_admin, require_auth, require_self_or_admin

bp = Blueprint("pedidos", __name__)


def _notifier():
    return current_app.extensions["notification_service"]


@bp.post("/pedidos")
@require_auth
def criar_pedido():
    resultado = pedido_controller.criar(get_db(), _notifier(), g.identidade, request.get_json(silent=True))
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


@bp.get("/pedidos")
@require_admin
def listar_todos_pedidos():
    return jsonify({"dados": pedido_controller.listar(get_db()), "sucesso": True}), 200


@bp.get("/pedidos/usuario/<int:usuario_id>")
@require_self_or_admin("usuario_id")
def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_controller.listar_por_usuario(get_db(), usuario_id), "sucesso": True}), 200


@bp.put("/pedidos/<int:pedido_id>/status")
@require_admin
def atualizar_status_pedido(pedido_id):
    pedido_controller.atualizar_status(get_db(), _notifier(), pedido_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
