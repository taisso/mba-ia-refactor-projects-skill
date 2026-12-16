from flask import Blueprint, current_app, g, jsonify, request

from controllers import task_controller
from middlewares.auth import require_auth

task_bp = Blueprint("tasks", __name__)


def _notifier():
    return current_app.extensions["notifier"]


@task_bp.route("/tasks", methods=["GET"])
@require_auth
def get_tasks():
    return jsonify(task_controller.list_tasks()), 200


@task_bp.route("/tasks/<int:task_id>", methods=["GET"])
@require_auth
def get_task(task_id):
    return jsonify(task_controller.get_task(task_id)), 200


@task_bp.route("/tasks", methods=["POST"])
@require_auth
def create_task():
    data = request.get_json(silent=True)
    return jsonify(task_controller.create_task(data, g.current_user, _notifier())), 201


@task_bp.route("/tasks/<int:task_id>", methods=["PUT"])
@require_auth  # dono da task ou admin: verificado no controller
def update_task(task_id):
    data = request.get_json(silent=True)
    return jsonify(task_controller.update_task(task_id, data, g.current_user, _notifier())), 200


@task_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
@require_auth  # dono da task ou admin: verificado no controller
def delete_task(task_id):
    return jsonify(task_controller.delete_task(task_id, g.current_user)), 200


@task_bp.route("/tasks/search", methods=["GET"])
@require_auth
def search_tasks():
    return jsonify(task_controller.search_tasks(request.args)), 200


@task_bp.route("/tasks/stats", methods=["GET"])
@require_auth
def task_stats():
    return jsonify(task_controller.task_stats()), 200
