"""Notificações de pedido. Hoje só registra em log; troque a implementação para e-mail/SMS/push reais."""
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("Notificação: pedido %s criado para usuário %s (email/sms/push)", pedido_id, usuario_id)

    def status_alterado(self, pedido_id, status):
        logger.info("Notificação: pedido %s mudou para '%s'", pedido_id, status)
