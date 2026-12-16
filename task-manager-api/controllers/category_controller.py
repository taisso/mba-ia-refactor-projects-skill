"""Casos de uso de categorias."""
import logging

from config.constants import DEFAULT_COLOR
from controllers import validators as v
from database import db
from errors import NotFoundError, ValidationError
from models.category import Category
from models.task import Task

logger = logging.getLogger(__name__)


def _get_category(category_id):
    category = Category.get(category_id)
    if not category:
        raise NotFoundError("Categoria não encontrada")
    return category


def list_categories():
    result = []
    for category, task_count in Category.all_with_task_count():
        data = category.to_dict()
        data["task_count"] = task_count
        result.append(data)
    return result


def create_category(data):
    v.require_body(data)
    name = data.get("name")
    if not name:
        raise ValidationError("Nome é obrigatório")
    v.validate_name(name)
    category = Category(
        name=name,
        description=data.get("description", ""),
        color=v.validate_color(data.get("color", DEFAULT_COLOR)),
    )
    db.session.add(category)
    db.session.commit()
    logger.info("Categoria criada: %s", category.id)
    return category.to_dict()


def update_category(category_id, data):
    category = _get_category(category_id)
    v.require_body(data)
    if "name" in data:
        category.name = v.validate_name(data["name"])
    if "description" in data:
        category.description = data["description"]
    if "color" in data:
        category.color = v.validate_color(data["color"])
    db.session.commit()
    return category.to_dict()


def delete_category(category_id):
    """Desvincula as tasks da categoria e a remove, na mesma transação."""
    category = _get_category(category_id)
    try:
        Task.detach_category(category_id)
        db.session.delete(category)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    logger.info("Categoria deletada: %s", category_id)
    return {"message": "Categoria deletada"}
