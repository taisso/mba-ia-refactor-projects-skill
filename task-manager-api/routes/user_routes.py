from flask import Blueprint, current_app, g, jsonify, request

from controllers import user_controller
from middlewares.auth import optional_auth, require_admin, require_self_or_admin

user_bp = Blueprint("users", __name__)


@user_bp.route("/users", methods=["GET"])
@require_admin
def get_users():
    return jsonify(user_controller.list_users()), 200


@user_bp.route("/users/<int:user_id>", methods=["GET"])
@require_self_or_admin("user_id")
def get_user(user_id):
    return jsonify(user_controller.get_user(user_id)), 200


@user_bp.route("/users", methods=["POST"])
@optional_auth
def create_user():
    return jsonify(user_controller.create_user(request.get_json(silent=True), g.current_user)), 201


@user_bp.route("/users/<int:user_id>", methods=["PUT"])
@require_self_or_admin("user_id")
def update_user(user_id):
    return jsonify(user_controller.update_user(user_id, request.get_json(silent=True), g.current_user)), 200


@user_bp.route("/users/<int:user_id>", methods=["DELETE"])
@require_self_or_admin("user_id")
def delete_user(user_id):
    return jsonify(user_controller.delete_user(user_id)), 200


@user_bp.route("/users/<int:user_id>/tasks", methods=["GET"])
@require_self_or_admin("user_id")
def get_user_tasks(user_id):
    return jsonify(user_controller.user_tasks(user_id)), 200


@user_bp.route("/login", methods=["POST"])
def login():
    token_service = current_app.extensions["token_service"]
    return jsonify(user_controller.login(request.get_json(silent=True), token_service)), 200
