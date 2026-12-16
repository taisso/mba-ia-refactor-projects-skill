"""Autenticação por token Bearer assinado e autorização por rota (matriz de acesso)."""
from functools import wraps

from flask import g, request

from errors import ForbiddenError, UnauthorizedError
from models.user import User
from services import token_service


def current_identity():
    """Usuário ativo do header Authorization: Bearer <token>, ou None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    user_id = token_service.read_token(header[len("Bearer "):].strip())
    if user_id is None:
        return None
    user = User.get(user_id)
    return user if user and user.active else None


def optional_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = current_identity()
        return fn(*args, **kwargs)
    return wrapper


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = current_identity()
        if g.current_user is None:
            raise UnauthorizedError("Autenticação necessária")
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    @require_auth
    def wrapper(*args, **kwargs):
        if not g.current_user.is_admin():
            raise ForbiddenError("Acesso restrito a administradores")
        return fn(*args, **kwargs)
    return wrapper


def require_self_or_admin(param="user_id"):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            user = g.current_user
            if not user.is_admin() and user.id != kwargs[param]:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
