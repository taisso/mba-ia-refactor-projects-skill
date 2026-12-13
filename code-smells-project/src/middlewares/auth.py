"""Autorização das rotas administrativas via header X-Admin-Token."""
from functools import wraps
from hmac import compare_digest

from flask import current_app, request

from src.errors import UnauthorizedError


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN", "")
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not compare_digest(recebido.encode(), esperado.encode()):
            raise UnauthorizedError("Acesso administrativo requer X-Admin-Token válido")
        return fn(*args, **kwargs)

    return wrapper
