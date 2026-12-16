"""Casos de uso de tasks."""
import logging

from config.constants import DEFAULT_PRIORITY, DEFAULT_STATUS
from controllers import validators as v
from database import db
from errors import ForbiddenError, NotFoundError, ValidationError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow

logger = logging.getLogger(__name__)


def _get_task(task_id):
    task = Task.get(task_id)
    if not task:
        raise NotFoundError("Task não encontrada")
    return task


def _ensure_user(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    return user


def _ensure_category(category_id):
    if not Category.get(category_id):
        raise NotFoundError("Categoria não encontrada")


def _ensure_can_assign(actor, user_id):
    """Não-admin só cria/atribui tasks para si mesmo (ou sem responsável)."""
    if user_id and not actor.is_admin() and user_id != actor.id:
        raise ForbiddenError("Apenas administradores atribuem tasks a outros usuários")


def _ensure_owner_or_admin(actor, task):
    if not actor.is_admin() and task.user_id != actor.id:
        raise ForbiddenError("Acesso negado")


def list_tasks():
    return [t.to_dict(include_overdue=True, include_relations=True) for t in Task.all_with_relations()]


def get_task(task_id):
    return _get_task(task_id).to_dict(include_overdue=True)


def create_task(data, actor, notifier):
    v.require_body(data)
    title = data.get("title")
    if not title:
        raise ValidationError("Título é obrigatório")
    v.validate_title(title)
    status = v.validate_status(data.get("status", DEFAULT_STATUS))
    priority = v.validate_priority(data.get("priority", DEFAULT_PRIORITY))
    user_id = v.validate_optional_id(data.get("user_id"), "user_id")
    category_id = v.validate_optional_id(data.get("category_id"), "category_id")

    assignee = _ensure_user(user_id) if user_id else None
    if category_id:
        _ensure_category(category_id)
    _ensure_can_assign(actor, user_id)

    task = Task(
        title=title,
        description=data.get("description", ""),
        status=status,
        priority=priority,
        user_id=user_id,
        category_id=category_id,
    )
    if data.get("due_date"):
        task.due_date = v.parse_due_date(data["due_date"], "Formato de data inválido. Use YYYY-MM-DD")
    if data.get("tags"):
        task.tags = v.normalize_tags(data["tags"])

    db.session.add(task)
    db.session.commit()
    logger.info("Task criada: %s - %s", task.id, task.title)
    if assignee:
        notifier.notify_task_assigned(assignee, task)
    return task.to_dict()


def update_task(task_id, data, actor, notifier):
    task = _get_task(task_id)
    _ensure_owner_or_admin(actor, task)
    v.require_body(data)

    if "title" in data:
        task.title = v.validate_title(data["title"])
    if "description" in data:
        task.description = data["description"]
    if "status" in data:
        task.status = v.validate_status(data["status"])
    if "priority" in data:
        task.priority = v.validate_priority(data["priority"])

    new_assignee = None
    if "user_id" in data:
        user_id = v.validate_optional_id(data["user_id"], "user_id")
        if user_id:
            new_assignee = _ensure_user(user_id)
        _ensure_can_assign(actor, user_id)
        if user_id == task.user_id:
            new_assignee = None  # sem reatribuição, sem notificação
        task.user_id = user_id
    if "category_id" in data:
        category_id = v.validate_optional_id(data["category_id"], "category_id")
        if category_id:
            _ensure_category(category_id)
        task.category_id = category_id
    if "due_date" in data:
        task.due_date = v.parse_due_date(data["due_date"], "Formato de data inválido") if data["due_date"] else None
    if "tags" in data:
        task.tags = v.normalize_tags(data["tags"])

    db.session.commit()
    logger.info("Task atualizada: %s", task.id)
    if new_assignee:
        notifier.notify_task_assigned(new_assignee, task)
    return task.to_dict()


def delete_task(task_id, actor):
    task = _get_task(task_id)
    _ensure_owner_or_admin(actor, task)
    db.session.delete(task)
    db.session.commit()
    logger.info("Task deletada: %s", task_id)
    return {"message": "Task deletada com sucesso"}


def search_tasks(args):
    tasks = Task.search(
        text=args.get("q", ""),
        status=args.get("status", ""),
        priority=v.parse_int_param(args.get("priority"), "priority"),
        user_id=v.parse_int_param(args.get("user_id"), "user_id"),
    )
    return [t.to_dict() for t in tasks]


def task_stats():
    by_status = Task.count_by(Task.status)
    total = sum(by_status.values())
    done = by_status.get("done", 0)
    return {
        "total": total,
        "pending": by_status.get("pending", 0),
        "in_progress": by_status.get("in_progress", 0),
        "done": done,
        "cancelled": by_status.get("cancelled", 0),
        "overdue": len(Task.overdue(utcnow())),
        "completion_rate": round((done / total) * 100, 2) if total > 0 else 0,
    }
