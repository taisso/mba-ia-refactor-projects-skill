"""Validação única de payloads. Mensagens e ordem das checagens iguais às rotas originais.

Checagens que dependem do banco (usuário/categoria existentes, e-mail duplicado) chegam
como callables para manter a ordem original sem acoplar este módulo aos models.
"""
import re
from datetime import datetime

from config.constants import (
    DATE_FORMAT, DEFAULT_COLOR, DEFAULT_PRIORITY, DEFAULT_ROLE, DEFAULT_STATUS, EMAIL_PATTERN,
    MIN_PASSWORD_LENGTH, PRIORITY_MAX, PRIORITY_MIN, TASK_STATUSES, TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH, USER_ROLES,
)
from errors import ConflictError, NotFoundError, ValidationError

_EMAIL_RE = re.compile(EMAIL_PATTERN)


def require_payload(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


# ---- tasks --------------------------------------------------------------------

def _title(value, required):
    if required and not value:
        raise ValidationError('Título é obrigatório')
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def _status(value):
    if value not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return value


def _priority(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError('Prioridade inválida')
    if not PRIORITY_MIN <= value <= PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return value


def _due_date(value, error_message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def _tags(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return value
    raise ValidationError('Tags inválidas')


def _reference(value, exists, message):
    if value and not exists(value):
        raise NotFoundError(message)
    return value


def parse_task(data, *, partial, user_exists, category_exists):
    """Retorna os campos validados. `partial=True` (PUT) só valida o que veio no payload."""
    data = require_payload(data)
    fields = {}

    def present(key):
        return not partial or key in data

    if present('title'):
        fields['title'] = _title(data.get('title'), required=not partial)
    if present('description'):
        fields['description'] = data.get('description', '')
    if present('status'):
        fields['status'] = _status(data.get('status', DEFAULT_STATUS))
    if present('priority'):
        fields['priority'] = _priority(data.get('priority', DEFAULT_PRIORITY))
    if present('user_id'):
        fields['user_id'] = _reference(data.get('user_id'), user_exists, 'Usuário não encontrado')
    if present('category_id'):
        fields['category_id'] = _reference(data.get('category_id'), category_exists, 'Categoria não encontrada')
    if present('due_date'):
        message = 'Formato de data inválido' if partial else 'Formato de data inválido. Use YYYY-MM-DD'
        fields['due_date'] = _due_date(data.get('due_date'), message)
    if present('tags'):
        fields['tags'] = _tags(data.get('tags'))
    return fields


def parse_search_filters(args):
    def as_int(name, message):
        raw = args.get(name, '')
        if not raw:
            return None
        try:
            return int(raw)
        except ValueError:
            raise ValidationError(message)

    return {
        'text': args.get('q', ''),
        'status': args.get('status', ''),
        'priority': as_int('priority', 'Prioridade inválida'),
        'user_id': as_int('user_id', 'user_id inválido'),
    }


# ---- users --------------------------------------------------------------------

def _email(value):
    if not isinstance(value, str) or not _EMAIL_RE.match(value):
        raise ValidationError('Email inválido')
    return value


def _password(value, message):
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return value


def _role(value):
    if value not in USER_ROLES:
        raise ValidationError('Role inválido')
    return value


def _ensure_email_free(email, email_taken):
    if email_taken(email):
        raise ConflictError('Email já cadastrado')


def parse_new_user(data, *, email_taken):
    data = require_payload(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _email(email)
    _password(password, f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    _ensure_email_free(email, email_taken)
    role = _role(data.get('role', DEFAULT_ROLE))
    return {'name': name, 'email': email, 'password': password, 'role': role}


def parse_user_update(data, *, email_taken):
    data = require_payload(data)
    fields = {}
    if 'name' in data:
        if not data['name'] or not isinstance(data['name'], str):
            raise ValidationError('Nome é obrigatório')
        fields['name'] = data['name']
    if 'email' in data:
        fields['email'] = _email(data['email'])
        _ensure_email_free(fields['email'], email_taken)
    if 'password' in data:
        fields['password'] = _password(data['password'], 'Senha muito curta')
    if 'role' in data:
        fields['role'] = _role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Campo active deve ser booleano')
        fields['active'] = data['active']
    return fields


def parse_login(data):
    data = require_payload(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    return email, password


# ---- categories ---------------------------------------------------------------

def _color(value):
    if not isinstance(value, str) or len(value) != 7 or not value.startswith('#'):
        raise ValidationError('Cor inválida')
    return value


def parse_category(data, *, partial):
    if partial and isinstance(data, dict):
        pass  # PUT aceita {} (nada a alterar), como no original
    else:
        data = require_payload(data)
    fields = {}
    if not partial:
        if not data.get('name'):
            raise ValidationError('Nome é obrigatório')
        fields['name'] = data['name']
        fields['description'] = data.get('description', '')
        fields['color'] = _color(data.get('color', DEFAULT_COLOR))
        return fields
    for key in ('name', 'description'):
        if key in data:
            fields[key] = data[key]
    if 'color' in data:
        fields['color'] = _color(data['color'])
    return fields

