"""Casos de uso de usuários e autenticação."""
import logging

from src.config.constants import TIPO_USUARIO_PADRAO
from src.controllers.validators import exigir_objeto
from src.database import transaction
from src.errors import NotFoundError, UnauthorizedError, ValidationError
from src.models import usuario_model
from src.services.password_service import hash_password, verify_password

logger = logging.getLogger(__name__)


def listar(db) -> list[dict]:
    return usuario_model.listar(db)


def obter(db, usuario_id: int) -> dict:
    usuario = usuario_model.buscar_por_id(db, usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar(db, dados) -> int:
    dados = exigir_objeto(dados)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")

    with transaction(db):
        usuario_id = usuario_model.criar(db, nome, email, hash_password(senha), TIPO_USUARIO_PADRAO)
    logger.info("Usuário criado com ID %s", usuario_id)
    return usuario_id


def login(db, dados) -> dict:
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha or not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha são obrigatórios")

    for row in usuario_model.buscar_credenciais_por_email(db, email):
        if verify_password(row["senha"], senha):
            logger.info("Login bem-sucedido do usuário %s", row["id"])
            return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}

    logger.info("Tentativa de login falhou")
    raise UnauthorizedError("Email ou senha inválidos")
