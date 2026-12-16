"""Notificações por e-mail. Configuração injetada; sem SMTP configurado, só registra em log."""
import logging
import smtplib

from utils.time import utcnow

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, smtp_host="", smtp_port=587, smtp_user="", smtp_password=""):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.notifications = []

    @classmethod
    def from_config(cls, config):
        return cls(
            smtp_host=config.get("SMTP_HOST", ""),
            smtp_port=config.get("SMTP_PORT", 587),
            smtp_user=config.get("SMTP_USER", ""),
            smtp_password=config.get("SMTP_PASSWORD", ""),
        )

    def send_email(self, to, subject, body):
        if not self.smtp_host:
            logger.info("SMTP não configurado; e-mail para %s não enviado: %s", to, subject)
            return False
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as server:
                server.starttls()
                if self.smtp_user:
                    server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.smtp_user, to, f"Subject: {subject}\n\n{body}")
            logger.info("E-mail enviado para %s", to)
            return True
        except (smtplib.SMTPException, OSError):
            logger.exception("Falha ao enviar e-mail para %s", to)
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        self.send_email(user.email, subject, body)
        self.notifications.append({
            "type": "task_assigned",
            "user_id": user.id,
            "task_id": task.id,
            "timestamp": utcnow(),
        })
        logger.info("Notificação task_assigned registrada: task %s -> usuário %s", task.id, user.id)

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id):
        return [n for n in self.notifications if n["user_id"] == user_id]
