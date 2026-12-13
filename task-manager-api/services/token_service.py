"""Tokens de login assinados (HMAC com SECRET_KEY) e com validade."""
from itsdangerous import BadSignature, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age

    def issue(self, user_id):
        return self._serializer.dumps({'uid': user_id})

    def verify(self, token):
        """Retorna o id do usuário ou None se o token for inválido/expirado."""
        try:
            data = self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:  # inclui SignatureExpired
            return None
        return data.get('uid') if isinstance(data, dict) else None
