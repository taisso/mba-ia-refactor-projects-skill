"""Casos de uso de usuários e autenticação."""
import logging

from src.config.constants import TIPO_CLIENTE
from src.controllers.validators import validar_login, validar_usuario
from src.errors import ConflictError, NotFoundError, UnauthorizedError
from src.models import usuario_model
from src.services import password_service

logger = logging.getLogger(__name__)


def listar(db):
    return usuario_model.listar(db)


def obter(db, usuario_id):
    usuario = usuario_model.buscar_por_id(db, usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar(db, dados):
    usuario = validar_usuario(dados)
    if usuario_model.buscar_por_email(db, usuario["email"]):
        raise ConflictError("Email já cadastrado")
    senha_hash = password_service.gerar_hash(usuario["senha"])
    usuario_id = usuario_model.criar(db, usuario["nome"], usuario["email"], senha_hash, TIPO_CLIENTE)
    logger.info("Usuário criado: id %s", usuario_id)
    return usuario_id


def login(db, token_service, dados):
    email, senha = validar_login(dados)
    row = usuario_model.buscar_por_email(db, email)
    if not row or not password_service.verificar(row["senha"], senha):
        logger.info("Login recusado")
        raise UnauthorizedError("Email ou senha inválidos")
    logger.info("Login bem-sucedido: usuário %s", row["id"])
    return usuario_model.to_login_dict(row), token_service.emitir(row["id"], row["tipo"])
