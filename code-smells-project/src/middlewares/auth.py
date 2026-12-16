"""Autenticação (token Bearer assinado) e autorização por nível de acesso (matriz P-06).

Níveis: require_auth (autenticado), require_self_or_admin(param) (dono do id da URL ou admin),
require_admin. Opcionalmente, o header X-Admin-Token com ADMIN_TOKEN da config dá acesso admin.
"""
from functools import wraps
from hmac import compare_digest

from flask import current_app, g, request

from src.config.constants import TIPO_ADMIN
from src.errors import ForbiddenError, UnauthorizedError


def _identidade():
    admin_token = current_app.config.get("ADMIN_TOKEN") or ""
    enviado = request.headers.get("X-Admin-Token", "")
    if admin_token and enviado and compare_digest(enviado, admin_token):
        return {"id": None, "tipo": TIPO_ADMIN}
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    return current_app.extensions["token_service"].ler(auth[len("Bearer "):].strip())


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.identidade = _identidade()
        if not g.identidade:
            raise UnauthorizedError("Autenticação necessária")
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    @require_auth
    def wrapper(*args, **kwargs):
        if g.identidade["tipo"] != TIPO_ADMIN:
            raise ForbiddenError("Acesso restrito a administradores")
        return fn(*args, **kwargs)
    return wrapper


def require_self_or_admin(param):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            ident = g.identidade
            if ident["tipo"] != TIPO_ADMIN and ident["id"] != kwargs[param]:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
