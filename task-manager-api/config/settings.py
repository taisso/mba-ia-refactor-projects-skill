"""Configuração lida do ambiente. Nenhum segredo literal no código."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)


def _secret_key():
    key = os.environ.get("SECRET_KEY")
    if not key:
        key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida; usando chave aleatória temporária (tokens expiram a cada restart).")
    return key


def load_settings():
    """Monta o dict de config da app a partir das variáveis de ambiente."""
    return {
        "SECRET_KEY": _secret_key(),
        "SQLALCHEMY_DATABASE_URI": os.environ.get("DATABASE_URL", "sqlite:///tasks.db"),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "TOKEN_TTL_SECONDS": int(os.environ.get("TOKEN_TTL_SECONDS", "3600")),
        "CORS_ORIGINS": os.environ.get("CORS_ORIGINS", "*"),
        "SMTP_HOST": os.environ.get("SMTP_HOST", ""),
        "SMTP_PORT": int(os.environ.get("SMTP_PORT", "587")),
        "SMTP_USER": os.environ.get("SMTP_USER", ""),
        "SMTP_PASSWORD": os.environ.get("SMTP_PASSWORD", ""),
        "LOG_LEVEL": os.environ.get("LOG_LEVEL", "INFO"),
    }


def server_options():
    """Parâmetros do servidor de desenvolvimento (python app.py)."""
    return {
        "host": os.environ.get("HOST", "127.0.0.1"),
        "port": int(os.environ.get("PORT", "5000")),
        "debug": os.environ.get("FLASK_DEBUG", "0") == "1",
    }
