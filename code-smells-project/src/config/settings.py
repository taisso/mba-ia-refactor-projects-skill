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
    DATABASE_PATH: str
    ADMIN_TOKEN: str
    SEED_ADMIN_PASSWORD: str
    AMBIENTE: str


def _env_bool(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def load_settings() -> Settings:
    secret_key = os.environ.get("SECRET_KEY", "")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida; usando chave aleatória temporária (não sobrevive a restart).")

    admin_token = os.environ.get("ADMIN_TOKEN", "")
    if not admin_token:
        logger.warning("ADMIN_TOKEN não definido; rotas /admin/* ficarão bloqueadas.")

    return Settings(
        SECRET_KEY=secret_key,
        DEBUG=_env_bool("FLASK_DEBUG"),
        HOST=os.environ.get("HOST", "127.0.0.1"),
        PORT=int(os.environ.get("PORT", "5000")),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", "loja.db"),
        ADMIN_TOKEN=admin_token,
        SEED_ADMIN_PASSWORD=os.environ.get("SEED_ADMIN_PASSWORD", ""),
        AMBIENTE=os.environ.get("APP_ENV", "producao"),
    )
