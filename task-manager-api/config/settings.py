"""Configuração da aplicação lida do ambiente, com defaults seguros."""
import logging
import os
import secrets
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Settings:
    SECRET_KEY: str
    DEBUG: bool
    HOST: str
    PORT: int
    DATABASE_URL: str
    ADMIN_TOKEN: str
    TOKEN_MAX_AGE: int
    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASSWORD: str


def _env_bool(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def load_settings() -> Settings:
    secret_key = os.environ.get("SECRET_KEY", "")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida; usando chave aleatória temporária (tokens não sobrevivem a restart).")

    admin_token = os.environ.get("ADMIN_TOKEN", "")
    if not admin_token:
        logger.warning("ADMIN_TOKEN não definido; rotas administrativas aceitam apenas token de login de um admin.")

    return Settings(
        SECRET_KEY=secret_key,
        DEBUG=_env_bool("FLASK_DEBUG"),
        HOST=os.environ.get("HOST", "127.0.0.1"),
        PORT=int(os.environ.get("PORT", "5000")),
        DATABASE_URL=os.environ.get("DATABASE_URL", "sqlite:///tasks.db"),
        ADMIN_TOKEN=admin_token,
        TOKEN_MAX_AGE=int(os.environ.get("TOKEN_MAX_AGE", "86400")),
        SMTP_HOST=os.environ.get("SMTP_HOST", ""),
        SMTP_PORT=int(os.environ.get("SMTP_PORT", "587")),
        SMTP_USER=os.environ.get("SMTP_USER", ""),
        SMTP_PASSWORD=os.environ.get("SMTP_PASSWORD", ""),
    )
