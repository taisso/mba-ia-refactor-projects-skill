"""Identificação do chamador e autorização das rotas administrativas.

Aceita duas credenciais:
- `Authorization: Bearer <token>` emitido por POST /login (assinado) de um usuário admin ativo;
- `X-Admin-Token: <ADMIN_TOKEN>` para automação/operação.
"""
from functools import wraps
from hmac import compare_digest

from flask import current_app, request

from errors import ForbiddenError, UnauthorizedError
from models.user import User


def _valid_admin_token():
    expected = current_app.config.get('ADMIN_TOKEN', '')
    received = request.headers.get('X-Admin-Token', '')
    return bool(expected and received) and compare_digest(received.encode(), expected.encode())


def current_user():
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    user_id = current_app.extensions['token_service'].verify(header[len('Bearer '):].strip())
    user = User.get(user_id) if user_id else None
    return user if user and user.active else None


def is_admin_request():
    if _valid_admin_token():
        return True
    user = current_user()
    return bool(user and user.is_admin())


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_admin_request():
            if current_user():
                raise ForbiddenError('Acesso restrito a administradores')
            raise UnauthorizedError('Acesso restrito a administradores')
        return fn(*args, **kwargs)
    return wrapper
