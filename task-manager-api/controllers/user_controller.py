"""Casos de uso de usuários e autenticação."""
import logging

from config.constants import ROLE_USER
from controllers import validators as v
from database import db
from errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from models.task import Task
from models.user import User
from services import token_service

logger = logging.getLogger(__name__)


def _get_user(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    return user


def _ensure_email_free(email, own_id=None):
    existing = User.find_by_email(email)
    if existing and existing.id != own_id:
        raise ConflictError("Email já cadastrado")


def list_users():
    users = []
    for user, task_count in User.all_with_task_count():
        data = user.to_dict()
        data["task_count"] = task_count
        users.append(data)
    return users


def get_user(user_id):
    user = _get_user(user_id)
    data = user.to_dict()
    data["tasks"] = [t.to_dict() for t in Task.for_user(user_id)]
    return data


def create_user(data, actor):
    """Cadastro público com role 'user'; outros roles só por admin."""
    v.require_body(data)
    name, email, password = data.get("name"), data.get("email"), data.get("password")
    role = data.get("role", ROLE_USER)
    if not name:
        raise ValidationError("Nome é obrigatório")
    if not email:
        raise ValidationError("Email é obrigatório")
    if not password:
        raise ValidationError("Senha é obrigatória")
    v.validate_name(name)
    v.validate_email(email)
    v.validate_password(password, "Senha deve ter no mínimo 4 caracteres")
    _ensure_email_free(email)
    v.validate_role(role)
    if role != ROLE_USER:
        if actor is None:
            raise UnauthorizedError("Autenticação necessária para criar usuário com este role")
        if not actor.is_admin():
            raise ForbiddenError("Apenas administradores definem role")

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    logger.info("Usuário criado: %s", user.id)
    return user.to_dict()


def update_user(user_id, data, actor):
    """Rota restrita a dono ou admin (middleware); role/active exigem admin."""
    user = _get_user(user_id)
    v.require_body(data)
    if ("role" in data or "active" in data) and not actor.is_admin():
        raise ForbiddenError("Apenas administradores alteram role ou active")

    if "name" in data:
        user.name = v.validate_name(data["name"])
    if "email" in data:
        v.validate_email(data["email"])
        _ensure_email_free(data["email"], own_id=user_id)
        user.email = data["email"]
    if "password" in data:
        user.set_password(v.validate_password(data["password"], "Senha muito curta"))
    if "role" in data:
        user.role = v.validate_role(data["role"])
    if "active" in data:
        user.active = v.validate_active(data["active"])

    db.session.commit()
    logger.info("Usuário atualizado: %s", user_id)
    return user.to_dict()


def delete_user(user_id):
    """Apaga as tasks do usuário e o usuário numa única transação."""
    user = _get_user(user_id)
    try:
        Task.delete_for_user(user_id)
        db.session.delete(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    logger.info("Usuário deletado: %s", user_id)
    return {"message": "Usuário deletado com sucesso"}


def get_user_tasks(user_id):
    _get_user(user_id)
    return [t.to_summary_dict() for t in Task.for_user(user_id)]


def login(data):
    v.require_body(data)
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

    if user.needs_rehash():  # migra hash MD5 legado para scrypt
        user.set_password(password)
        db.session.commit()
        logger.info("Hash de senha migrado para o usuário %s", user.id)

    return {
        "message": "Login realizado com sucesso",
        "user": user.to_dict(),
        "token": token_service.issue_token(user.id),
    }
