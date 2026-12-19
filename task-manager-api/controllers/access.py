"""Regras de autorização sobre recursos (dono ou admin)."""
from errors import ForbiddenError


def ensure_owner_or_admin(actor, owner_id):
    if actor.is_admin():
        return
    if owner_id is None or owner_id != actor.id:
        raise ForbiddenError("Acesso negado")


def ensure_admin(actor, message="Acesso restrito a administradores"):
    if actor is None or not actor.is_admin():
        raise ForbiddenError(message)
