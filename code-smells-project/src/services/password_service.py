"""Hashing de senha com salt (Werkzeug, já incluído no Flask)."""
from werkzeug.security import check_password_hash, generate_password_hash

_HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def hash_password(senha: str) -> str:
    return generate_password_hash(senha)


def verify_password(senha_hash: str, senha: str) -> bool:
    return bool(senha_hash) and check_password_hash(senha_hash, senha)


def is_hashed(valor: str | None) -> bool:
    return bool(valor) and valor.startswith(_HASH_PREFIXES)
