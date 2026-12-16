"""Hash de senha com salt (Werkzeug: scrypt). Aceita hashes MD5 legados para migração."""
import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

_LEGACY_MD5 = re.compile(r"^[0-9a-f]{32}$")


def hash_password(password):
    return generate_password_hash(password)


def is_legacy_hash(stored):
    return bool(stored) and bool(_LEGACY_MD5.match(stored))


def verify_password(stored, password):
    if not stored:
        return False
    if is_legacy_hash(stored):
        candidate = hashlib.md5(password.encode()).hexdigest()
        return hmac.compare_digest(stored, candidate)
    return check_password_hash(stored, password)
