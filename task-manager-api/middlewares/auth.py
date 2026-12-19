"""Autenticação por token assinado (Authorization: Bearer <token>) e autorização por rota."""
from functools import wraps

from flask import current_app, g, request

from errors import ForbiddenError, UnauthorizedError
from models.user import User


def _resolve_user():
    header = request.headers.get("Authorization", "")
    if not header:
        return None
    if not header.startswith("Bearer "):
        raise UnauthorizedError("Token inválido")
    user_id = current_app.extensions["token_service"].read(header[len("Bearer "):].strip())
    user = User.get(user_id) if user_id is not None else None
    if not user or not user.active:
        raise UnauthorizedError("Token inválido")
    return user


def optional_auth(fn):
    """Rota pública que muda de comportamento quando há credencial válida."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = _resolve_user()
        return fn(*args, **kwargs)
    return wrapper


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = _resolve_user()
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
