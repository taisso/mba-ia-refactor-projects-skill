from flask import Blueprint, current_app, jsonify, request

from src.controllers import pedido_controller
from src.database import get_db

bp = Blueprint("pedidos", __name__)


def _notifier():
    return current_app.extensions["notifier"]


@bp.post("/pedidos")
def criar_pedido():
    resultado = pedido_controller.criar(get_db(), _notifier(), request.get_json(silent=True))
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


@bp.get("/pedidos")
def listar_todos_pedidos():
    return jsonify({"dados": pedido_controller.listar_todos(get_db()), "sucesso": True}), 200


@bp.get("/pedidos/usuario/<int:usuario_id>")
def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_controller.listar_por_usuario(get_db(), usuario_id), "sucesso": True}), 200


@bp.put("/pedidos/<int:pedido_id>/status")
def atualizar_status_pedido(pedido_id):
    pedido_controller.atualizar_status(get_db(), _notifier(), pedido_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
