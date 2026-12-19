import logging

from database import db
from controllers import validators
from controllers.access import ensure_admin, ensure_owner_or_admin
from config.constants import STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utc_now

logger = logging.getLogger(__name__)


def _get_task_or_404(task_id):
    task = Task.get(task_id)
    if not task:
        raise NotFoundError("Task não encontrada")
    return task


def _ensure_user_exists(user_id):
    if user_id is None:
        return None
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    return user


def _ensure_category_exists(category_id):
    if category_id is not None and not Category.get(category_id):
        raise NotFoundError("Categoria não encontrada")


def list_tasks():
    return [task.to_dict(include_overdue=True, include_relations=True) for task in Task.list_with_relations()]


def get_task(task_id, actor):
    task = _get_task_or_404(task_id)
    ensure_owner_or_admin(actor, task.user_id)
    return task.to_dict(include_overdue=True)


def create_task(data, actor, notifier):
    fields = validators.validate_task_create(data)
    if not actor.is_admin():
        if fields["user_id"] is None:
            fields["user_id"] = actor.id
        elif fields["user_id"] != actor.id:
            ensure_admin(actor, "Somente administradores podem atribuir tasks a outros usuários")
    assignee = _ensure_user_exists(fields["user_id"])
    _ensure_category_exists(fields["category_id"])

    task = Task(**fields)
    db.session.add(task)
    db.session.commit()
    logger.info("Task criada: %s - %s", task.id, task.title)

    if assignee:
        notifier.notify_task_assigned(assignee, task)
    return task.to_dict()


def update_task(task_id, data, actor, notifier):
    task = _get_task_or_404(task_id)
    ensure_owner_or_admin(actor, task.user_id)
    changes = validators.validate_task_update(data)

    reassigned = "user_id" in changes and changes["user_id"] != task.user_id
    if reassigned:
        ensure_admin(actor, "Somente administradores podem reatribuir tasks")
    assignee = _ensure_user_exists(changes.get("user_id")) if reassigned else None
    if "category_id" in changes:
        _ensure_category_exists(changes["category_id"])

    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = utc_now()
    db.session.commit()
    logger.info("Task atualizada: %s", task.id)

    if assignee:
        notifier.notify_task_assigned(assignee, task)
    return task.to_dict()


def delete_task(task_id, actor):
    task = _get_task_or_404(task_id)
    ensure_owner_or_admin(actor, task.user_id)
    db.session.delete(task)
    db.session.commit()
    logger.info("Task deletada: %s", task_id)
    return {"message": "Task deletada com sucesso"}


def search_tasks(args):
    filters = validators.validate_search_filters(args)
    return [task.to_dict() for task in Task.search(**filters)]


def task_stats():
    total = Task.count()
    by_status = Task.count_by_status()
    done = by_status.get(STATUS_DONE, 0)
    now = utc_now()
    return {
        "total": total,
        "pending": by_status.get(STATUS_PENDING, 0),
        "in_progress": by_status.get(STATUS_IN_PROGRESS, 0),
        "done": done,
        "cancelled": by_status.get(STATUS_CANCELLED, 0),
        "overdue": len(Task.open_with_due_date_before(now)),
        "completion_rate": completion_rate(done, total),
    }


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0
