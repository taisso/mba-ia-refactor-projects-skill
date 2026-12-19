"""Token de acesso assinado (HMAC via itsdangerous, que já vem com o Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

_SALT = "auth-token"


class TokenService:
    def __init__(self, secret_key, ttl_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=_SALT)
        self._ttl = ttl_seconds

    def issue(self, user):
        return self._serializer.dumps({"id": user.id})

    def read(self, token):
        """Devolve o id do usuário ou None se o token for inválido/expirado."""
        try:
            payload = self._serializer.loads(token, max_age=self._ttl)
        except (BadSignature, SignatureExpired):
            return None
        user_id = payload.get("id") if isinstance(payload, dict) else None
        return user_id if isinstance(user_id, int) else None
