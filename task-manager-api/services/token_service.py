"""Token de acesso assinado (HMAC via itsdangerous, que já vem com o Flask) com expiração."""
from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

_SALT = "auth-token"


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def issue_token(user_id):
    return _serializer().dumps({"uid": user_id})


def read_token(token):
    """Devolve o id do usuário do token, ou None se inválido/expirado."""
    try:
        data = _serializer().loads(token, max_age=current_app.config["TOKEN_TTL_SECONDS"])
    except (BadSignature, SignatureExpired):
        return None
    return data.get("uid") if isinstance(data, dict) else None
