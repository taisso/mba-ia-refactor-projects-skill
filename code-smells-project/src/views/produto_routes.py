from flask import Blueprint, jsonify, request

from src.controllers import produto_controller
from src.database import get_db

bp = Blueprint("produtos", __name__)


@bp.get("/produtos")
def listar_produtos():
    return jsonify({"dados": produto_controller.listar(get_db()), "sucesso": True}), 200


@bp.get("/produtos/busca")
def buscar_produtos():
    resultados = produto_controller.buscar(
        get_db(),
        termo=request.args.get("q", ""),
        categoria=request.args.get("categoria"),
        preco_min=request.args.get("preco_min"),
        preco_max=request.args.get("preco_max"),
    )
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


@bp.get("/produtos/<int:produto_id>")
def buscar_produto(produto_id):
    return jsonify({"dados": produto_controller.obter(get_db(), produto_id), "sucesso": True}), 200


@bp.post("/produtos")
def criar_produto():
    produto_id = produto_controller.criar(get_db(), request.get_json(silent=True))
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


@bp.put("/produtos/<int:produto_id>")
def atualizar_produto(produto_id):
    produto_controller.atualizar(get_db(), produto_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


@bp.delete("/produtos/<int:produto_id>")
def deletar_produto(produto_id):
    produto_controller.deletar(get_db(), produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
