"""Casos de uso de categorias."""
from controllers.validators import parse_category
from database import save_changes, transaction
from errors import NotFoundError
from models.category import Category
from models.task import Task


def _get_or_404(category_id):
    category = Category.get(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories():
    task_counts = Task.count_grouped_by(Task.category_id)
    return [{**c.to_dict(), 'task_count': task_counts.get(c.id, 0)} for c in Category.list_all()]


def create_category(data):
    category = Category(**parse_category(data, partial=False))
    with transaction('Erro ao criar categoria') as session:
        session.add(category)
    return category.to_dict()


def update_category(category_id, data):
    category = _get_or_404(category_id)
    for key, value in parse_category(data, partial=True).items():
        setattr(category, key, value)
    save_changes('Erro ao atualizar')
    return category.to_dict()


def delete_category(category_id):
    category = _get_or_404(category_id)
    with transaction('Erro ao deletar') as session:
        session.delete(category)
    return {'message': 'Categoria deletada'}
