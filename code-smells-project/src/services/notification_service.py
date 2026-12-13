"""Notificações de pedido (simuladas via log; ponto único para integrar e-mail/SMS/push)."""
import logging

from src.config.constants import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        logger.info("Notificação [email] pedido %s criado para usuário %s", pedido_id, usuario_id)
        logger.info("Notificação [sms] pedido %s recebido", pedido_id)
        logger.info("Notificação [push] novo pedido %s recebido pelo sistema", pedido_id)

    def status_alterado(self, pedido_id: int, novo_status: str) -> None:
        if novo_status == STATUS_APROVADO:
            logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
        elif novo_status == STATUS_CANCELADO:
            logger.info("Notificação: pedido %s cancelado", pedido_id)
