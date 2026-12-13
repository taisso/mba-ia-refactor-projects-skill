"""Casos de uso de tasks."""
import logging

from config.constants import DONE_STATUS, TASK_STATUSES
from controllers.validators import parse_search_filters, parse_task
from database import save_changes, transaction
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow

logger = logging.getLogger(__name__)


def _user_exists(user_id):
    return User.get(user_id) is not None


def _category_exists(category_id):
    return Category.get(category_id) is not None


def _get_or_404(task_id):
    task = Task.get(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return task


def _apply(task, fields):
    for key, value in fields.items():
        if key == 'tags':
            task.set_tags(value)
        else:
            setattr(task, key, value)


def _notify_assignment(notifier, task):
    if task.user:
        notifier.notify_task_assigned(task.user, task)


def list_tasks():
    now = utcnow()
    return [t.to_dict(include_overdue=True, include_relations=True, now=now) for t in Task.list_with_relations()]


def get_task(task_id):
    return _get_or_404(task_id).to_dict(include_overdue=True)


def create_task(data, notifier):
    fields = parse_task(data, partial=False, user_exists=_user_exists, category_exists=_category_exists)
    task = Task()
    _apply(task, fields)
    with transaction('Erro ao criar task') as session:
        session.add(task)
    logger.info('Task criada: %s - %s', task.id, task.title)
    _notify_assignment(notifier, task)
    return task.to_dict()


def update_task(task_id, data, notifier):
    task = _get_or_404(task_id)
    fields = parse_task(data, partial=True, user_exists=_user_exists, category_exists=_category_exists)
    reassigned = 'user_id' in fields and fields['user_id'] != task.user_id
    _apply(task, fields)
    task.updated_at = utcnow()
    save_changes('Erro ao atualizar')
    logger.info('Task atualizada: %s', task.id)
    if reassigned:
        _notify_assignment(notifier, task)
    return task.to_dict()


def delete_task(task_id):
    task = _get_or_404(task_id)
    with transaction('Erro ao deletar') as session:
        session.delete(task)
    logger.info('Task deletada: %s', task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks(args):
    filters = parse_search_filters(args)
    return [t.to_dict() for t in Task.search(**filters)]


def task_stats():
    by_status = Task.count_grouped_by(Task.status)
    total = sum(by_status.values())
    done = by_status.get(DONE_STATUS, 0)
    stats = {status: by_status.get(status, 0) for status in TASK_STATUSES}
    stats.update({
        'total': total,
        'overdue': Task.count_overdue(utcnow()),
        'completion_rate': completion_rate(done, total),
    })
    return stats


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0
