"""Hash de senha com salt (scrypt via Werkzeug)."""
import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

_LEGACY_MD5 = re.compile(r"^[0-9a-f]{32}$")


def hash_password(password):
    return generate_password_hash(password)


def verify_password(stored_hash, password):
    if is_legacy_hash(stored_hash):
        # Hashes MD5 gravados pela versão anterior: aceitos uma vez e regravados em scrypt no login.
        candidate = hashlib.md5(password.encode()).hexdigest()
        return hmac.compare_digest(candidate, stored_hash)
    return check_password_hash(stored_hash, password)


def is_legacy_hash(stored_hash):
    return bool(stored_hash) and bool(_LEGACY_MD5.match(stored_hash))
