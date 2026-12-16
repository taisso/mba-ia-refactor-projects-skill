"""Configuração lida do ambiente. Não importa nenhuma outra camada."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)


def _bool(name, default=False):
    return os.environ.get(name, "1" if default else "0").strip().lower() in ("1", "true", "yes", "on")


def _secret_key():
    key = os.environ.get("SECRET_KEY")
    if not key:
        key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida; usando chave aleatória temporária (tokens expiram a cada restart).")
    return key


def load_settings():
    """Monta o dicionário de configuração da aplicação (vai para app.config)."""
    return {
        "SECRET_KEY": _secret_key(),
        "DEBUG": _bool("FLASK_DEBUG"),
        "HOST": os.environ.get("HOST", "127.0.0.1"),
        "PORT": int(os.environ.get("PORT", "5000")),
        "DATABASE_PATH": os.environ.get("DATABASE_PATH", "loja.db"),
        "APP_ENV": os.environ.get("APP_ENV", "producao"),
        "TOKEN_TTL_SECONDS": int(os.environ.get("TOKEN_TTL_SECONDS", "3600")),
        # Token de operação para rotas admin sem login (opcional; sem default).
        "ADMIN_TOKEN": os.environ.get("ADMIN_TOKEN", ""),
        "CORS_ORIGINS": os.environ.get("CORS_ORIGINS", "*"),
        # Senhas dos usuários de exemplo do seed. Ausentes → senha aleatória (não logada).
        "SEED_PASSWORDS": {
            "admin@loja.com": os.environ.get("SEED_ADMIN_PASSWORD", ""),
            "joao@email.com": os.environ.get("SEED_JOAO_PASSWORD", ""),
            "maria@email.com": os.environ.get("SEED_MARIA_PASSWORD", ""),
        },
    }
