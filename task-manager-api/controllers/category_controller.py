from database import db
from controllers import validators
from errors import NotFoundError
from models.category import Category
from models.task import Task


def _get_category_or_404(category_id):
    category = Category.get(category_id)
    if not category:
        raise NotFoundError("Categoria não encontrada")
    return category


def list_categories():
    counts = Task.count_by_category()
    result = []
    for category in Category.list_all():
        data = category.to_dict()
        data["task_count"] = counts.get(category.id, 0)
        result.append(data)
    return result


def create_category(data):
    category = Category(**validators.validate_category_create(data))
    db.session.add(category)
    db.session.commit()
    return category.to_dict()


def update_category(category_id, data):
    category = _get_category_or_404(category_id)
    for field, value in validators.validate_category_update(data).items():
        setattr(category, field, value)
    db.session.commit()
    return category.to_dict()


def delete_category(category_id):
    category = _get_category_or_404(category_id)
    db.session.delete(category)  # o relacionamento Task.category anula o category_id das tasks no mesmo commit
    db.session.commit()
    return {"message": "Categoria deletada"}
