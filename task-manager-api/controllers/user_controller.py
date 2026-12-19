import logging

from database import db
from controllers import validators
from controllers.access import ensure_admin
from config.constants import ROLE_USER
from errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from models.task import Task
from models.user import User

logger = logging.getLogger(__name__)


def _get_user_or_404(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    return user


def list_users():
    totals = Task.totals_by_user()
    result = []
    for user in User.list_all():
        data = user.to_dict()
        data["task_count"] = totals.get(user.id, (0, 0))[0]
        result.append(data)
    return result


def get_user(user_id):
    user = _get_user_or_404(user_id)
    data = user.to_dict()
    data["tasks"] = [task.to_dict() for task in Task.list_for_user(user_id)]
    return data


def create_user(data, actor):
    fields = validators.validate_user_create(data)
    if User.find_by_email(fields["email"]):
        raise ConflictError("Email já cadastrado")
    validators.validate_role(fields["role"])
    if fields["role"] != ROLE_USER:
        ensure_admin(actor, "Somente administradores podem definir role")

    user = User(name=fields["name"], email=fields["email"], role=fields["role"])
    user.set_password(fields["password"])
    db.session.add(user)
    db.session.commit()
    logger.info("Usuário criado: %s", user.id)
    return user.to_dict()


def update_user(user_id, data, actor):
    user = _get_user_or_404(user_id)
    changes = validators.validate_user_update(data)
    if ("role" in changes or "active" in changes) and not actor.is_admin():
        raise ForbiddenError("Somente administradores podem alterar role ou active")
    if "email" in changes:
        existing = User.find_by_email(changes["email"])
        if existing and existing.id != user_id:
            raise ConflictError("Email já cadastrado")

    password = changes.pop("password", None)
    for field, value in changes.items():
        setattr(user, field, value)
    if password is not None:
        user.set_password(password)
    db.session.commit()
    return user.to_dict()


def delete_user(user_id):
    user = _get_user_or_404(user_id)
    Task.delete_for_user(user_id)  # dependentes e pai no mesmo commit
    db.session.delete(user)
    db.session.commit()
    logger.info("Usuário deletado: %s", user_id)
    return {"message": "Usuário deletado com sucesso"}


def user_tasks(user_id):
    _get_user_or_404(user_id)
    return [task.to_summary_dict() for task in Task.list_for_user(user_id)]


def login(data, token_service):
    validators.require_body(data)
    email, password = data.get("email"), data.get("password")
    if not email or not password:
        raise ValidationError("Email e senha são obrigatórios")
    if not isinstance(email, str) or not isinstance(password, str):
        raise UnauthorizedError("Credenciais inválidas")

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError("Credenciais inválidas")
    if not user.active:
        raise ForbiddenError("Usuário inativo")
    if user.needs_rehash():
        user.set_password(password)
        db.session.commit()

    return {
        "message": "Login realizado com sucesso",
        "user": user.to_dict(),
        "token": token_service.issue(user),
    }
