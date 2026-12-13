"""Casos de uso de usuários e login."""
import logging

from config.constants import DEFAULT_ROLE
from controllers.validators import parse_login, parse_new_user, parse_user_update
from database import save_changes, transaction
from errors import ForbiddenError, NotFoundError, UnauthorizedError
from models.task import Task
from models.user import User
from utils.time import utcnow

logger = logging.getLogger(__name__)

PRIVILEGED_FIELDS = ('role', 'active')


def _get_or_404(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def _email_taken_by_other(user_id=None):
    def check(email):
        existing = User.find_by_email(email)
        return existing is not None and existing.id != user_id
    return check


def list_users():
    task_counts = Task.count_grouped_by(Task.user_id)
    return [{**u.to_dict(), 'task_count': task_counts.get(u.id, 0)} for u in User.list_all()]


def get_user(user_id):
    user = _get_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [t.to_dict() for t in Task.list_for_user(user_id)]
    return data


def create_user(data, actor_is_admin):
    fields = parse_new_user(data, email_taken=_email_taken_by_other())
    if fields['role'] != DEFAULT_ROLE and not actor_is_admin:
        raise ForbiddenError('Apenas administradores podem criar usuários com role privilegiado')
    user = User(name=fields['name'], email=fields['email'], role=fields['role'])
    user.set_password(fields['password'])
    with transaction('Erro ao criar usuário') as session:
        session.add(user)
    logger.info('Usuário criado: %s', user.id)
    return user.to_dict()


def update_user(user_id, data, actor_is_admin):
    user = _get_or_404(user_id)
    fields = parse_user_update(data, email_taken=_email_taken_by_other(user_id))
    if any(field in fields for field in PRIVILEGED_FIELDS) and not actor_is_admin:
        raise ForbiddenError('Apenas administradores podem alterar role ou active')
    password = fields.pop('password', None)
    for key, value in fields.items():
        setattr(user, key, value)
    if password is not None:
        user.set_password(password)
    save_changes('Erro ao atualizar')
    return user.to_dict()


def delete_user(user_id):
    user = _get_or_404(user_id)
    with transaction('Erro ao deletar') as session:
        Task.delete_for_user(user_id)
        session.delete(user)
    logger.info('Usuário deletado: %s', user_id)
    return {'message': 'Usuário deletado com sucesso'}


def user_tasks(user_id):
    _get_or_404(user_id)
    now = utcnow()
    return [t.to_summary_dict(now) for t in Task.list_for_user(user_id)]


def login(data, token_service):
    email, password = parse_login(data)
    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    if user.needs_rehash():  # migra hash MD5 legado para scrypt
        user.set_password(password)
        save_changes('Erro ao atualizar senha')
    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token_service.issue(user.id),
    }
