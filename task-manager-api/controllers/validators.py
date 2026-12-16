"""Validação de entrada centralizada. Mensagens e ordem das checagens seguem a API original."""
import re
from datetime import datetime

from config.constants import (
    COLOR_REGEX, DATE_FORMAT, EMAIL_REGEX, MIN_PASSWORD_LENGTH, PRIORITY_MAX, PRIORITY_MIN, ROLES,
    TASK_STATUSES, TITLE_MAX_LENGTH, TITLE_MIN_LENGTH,
)
from errors import ValidationError


def require_body(data):
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")
    return data


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


# ---- tasks -------------------------------------------------------------------
def validate_title(title):
    if not isinstance(title, str):
        raise ValidationError("Título inválido")
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError("Título muito curto")
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError("Título muito longo")
    return title


def validate_status(status):
    if not isinstance(status, str) or status not in TASK_STATUSES:
        raise ValidationError("Status inválido")
    return status


def validate_priority(priority):
    if not _is_int(priority) or not PRIORITY_MIN <= priority <= PRIORITY_MAX:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return priority


def validate_optional_id(value, field):
    if value is None:
        return None
    if not _is_int(value):
        raise ValidationError(f"{field} inválido")
    return value


def parse_due_date(value, message):
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message) from None


def normalize_tags(tags):
    if tags is None:
        return None
    if isinstance(tags, list):
        if not all(isinstance(t, str) for t in tags):
            raise ValidationError("Tags inválidas")
        return ",".join(tags)
    if isinstance(tags, str):
        return tags
    raise ValidationError("Tags inválidas")


def parse_int_param(raw, name):
    if raw in (None, ""):
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValidationError(f"Parâmetro {name} inválido") from None


# ---- usuários ----------------------------------------------------------------
def validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("Nome é obrigatório")
    return name


def validate_email(email):
    if not isinstance(email, str) or not re.match(EMAIL_REGEX, email):
        raise ValidationError("Email inválido")
    return email


def validate_password(password, message):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return password


def validate_role(role):
    if role not in ROLES:
        raise ValidationError("Role inválido")
    return role


def validate_active(active):
    if not isinstance(active, bool):
        raise ValidationError("Campo active deve ser booleano")
    return active


# ---- categorias --------------------------------------------------------------
def validate_color(color):
    if not isinstance(color, str) or not re.match(COLOR_REGEX, color):
        raise ValidationError("Cor inválida. Use o formato #RRGGBB")
    return color
