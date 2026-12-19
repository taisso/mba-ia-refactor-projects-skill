"""Validação de entrada compartilhada. Mantém as mensagens originais da API."""
import re
from datetime import datetime

from config.constants import (
    COLOR_PATTERN, DATE_FORMAT, DEFAULT_COLOR, DEFAULT_PRIORITY, DEFAULT_STATUS, EMAIL_PATTERN,
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, TASK_STATUSES, USER_ROLES,
)
from errors import ValidationError


def require_body(data):
    if not data or not isinstance(data, dict):
        raise ValidationError("Dados inválidos")
    return data


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _title(value):
    if not isinstance(value, str):
        raise ValidationError("Título inválido")
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError("Título muito curto")
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError("Título muito longo")
    return value


def _status(value):
    if value not in TASK_STATUSES:
        raise ValidationError("Status inválido")
    return value


def _priority(value):
    if not _is_int(value):
        raise ValidationError("Prioridade inválida")
    if value < MIN_PRIORITY or value > MAX_PRIORITY:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return value


def _optional_id(value, field):
    if value is None or value == "" or value == 0:
        return None
    if not _is_int(value):
        raise ValidationError(f"{field} inválido")
    return value


def _due_date(value, message):
    if not value:
        return None
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message) from None


def _tags(value):
    if value is None or value == "":
        return None
    if isinstance(value, list):
        if not all(isinstance(tag, str) for tag in value):
            raise ValidationError("Tags inválidas")
        return ",".join(value)
    if isinstance(value, str):
        return value
    raise ValidationError("Tags inválidas")


def validate_task_create(data):
    require_body(data)
    title = data.get("title")
    if not title:
        raise ValidationError("Título é obrigatório")
    return {
        "title": _title(title),
        "description": data.get("description", ""),
        "status": _status(data.get("status", DEFAULT_STATUS)),
        "priority": _priority(data.get("priority", DEFAULT_PRIORITY)),
        "user_id": _optional_id(data.get("user_id"), "user_id"),
        "category_id": _optional_id(data.get("category_id"), "category_id"),
        "due_date": _due_date(data.get("due_date"), "Formato de data inválido. Use YYYY-MM-DD"),
        "tags": _tags(data.get("tags")),
    }


def validate_task_update(data):
    require_body(data)
    changes = {}
    if "title" in data:
        changes["title"] = _title(data["title"])
    if "description" in data:
        changes["description"] = data["description"]
    if "status" in data:
        changes["status"] = _status(data["status"])
    if "priority" in data:
        changes["priority"] = _priority(data["priority"])
    if "user_id" in data:
        changes["user_id"] = _optional_id(data["user_id"], "user_id")
    if "category_id" in data:
        changes["category_id"] = _optional_id(data["category_id"], "category_id")
    if "due_date" in data:
        changes["due_date"] = _due_date(data["due_date"], "Formato de data inválido")
    if "tags" in data:
        changes["tags"] = _tags(data["tags"])
    return changes


def validate_search_filters(args):
    filters = {"text": args.get("q", ""), "status": args.get("status", ""), "priority": None, "user_id": None}
    for field, message in (("priority", "Prioridade inválida"), ("user_id", "user_id inválido")):
        raw = args.get(field, "")
        if raw:
            try:
                filters[field] = int(raw)
            except ValueError:
                raise ValidationError(message) from None
    return filters


def _valid_email(email):
    return isinstance(email, str) and re.match(EMAIL_PATTERN, email) is not None


def validate_user_create(data):
    require_body(data)
    name, email, password = data.get("name"), data.get("email"), data.get("password")
    if not name or not isinstance(name, str):
        raise ValidationError("Nome é obrigatório")
    if not email:
        raise ValidationError("Email é obrigatório")
    if not password:
        raise ValidationError("Senha é obrigatória")
    if not _valid_email(email):
        raise ValidationError("Email inválido")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("Senha deve ter no mínimo 4 caracteres")
    return {"name": name, "email": email, "password": password, "role": data.get("role", "user")}


def validate_role(role):
    if role not in USER_ROLES:
        raise ValidationError("Role inválido")
    return role


def validate_user_update(data):
    require_body(data)
    changes = {}
    if "name" in data:
        if not data["name"] or not isinstance(data["name"], str):
            raise ValidationError("Nome é obrigatório")
        changes["name"] = data["name"]
    if "email" in data:
        if not _valid_email(data["email"]):
            raise ValidationError("Email inválido")
        changes["email"] = data["email"]
    if "password" in data:
        if not isinstance(data["password"], str) or len(data["password"]) < MIN_PASSWORD_LENGTH:
            raise ValidationError("Senha muito curta")
        changes["password"] = data["password"]
    if "role" in data:
        changes["role"] = validate_role(data["role"])
    if "active" in data:
        if not isinstance(data["active"], bool):
            raise ValidationError("Active inválido")
        changes["active"] = data["active"]
    return changes


def _color(value):
    if not isinstance(value, str) or not re.match(COLOR_PATTERN, value):
        raise ValidationError("Cor inválida")
    return value


def validate_category_create(data):
    require_body(data)
    name = data.get("name")
    if not name or not isinstance(name, str):
        raise ValidationError("Nome é obrigatório")
    return {
        "name": name,
        "description": data.get("description", ""),
        "color": _color(data.get("color", DEFAULT_COLOR)),
    }


def validate_category_update(data):
    if not isinstance(data, dict):
        raise ValidationError("Dados inválidos")
    changes = {}
    if "name" in data:
        if not data["name"] or not isinstance(data["name"], str):
            raise ValidationError("Nome é obrigatório")
        changes["name"] = data["name"]
    if "description" in data:
        changes["description"] = data["description"]
    if "color" in data:
        changes["color"] = _color(data["color"])
    return changes
