"""Token de acesso assinado com HMAC (itsdangerous, dependência do Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key, ttl_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth-token")
        self._ttl = ttl_seconds

    def emitir(self, usuario_id, tipo):
        return self._serializer.dumps({"id": usuario_id, "tipo": tipo})

    def ler(self, token):
        try:
            return self._serializer.loads(token, max_age=self._ttl)
        except (BadSignature, SignatureExpired):
            return None
