"""Envio de e-mail (SMTP). Efeito colateral: nunca derruba a requisição."""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host="", port=587, user="", password="", sender="", starttls=True, timeout=10.0):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.sender = sender or user
        self.starttls = starttls
        self.timeout = timeout

    @classmethod
    def from_config(cls, config):
        return cls(
            host=config["SMTP_HOST"],
            port=config["SMTP_PORT"],
            user=config["SMTP_USER"],
            password=config["SMTP_PASSWORD"],
            sender=config["SMTP_FROM"],
            starttls=config["SMTP_STARTTLS"],
            timeout=config["SMTP_TIMEOUT"],
        )

    def _build_message(self, to, subject, body):
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = to
        message["Subject"] = " ".join(subject.split())  # título vindo do usuário pode trazer \n
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid()
        message.set_content(body)  # text/plain; charset=utf-8
        return message

    def send_email(self, to, subject, body):
        if not self.host:
            logger.info("SMTP não configurado; e-mail para %s não enviado", to)
            return False
        try:
            message = self._build_message(to, subject, body)
            with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                if self.starttls:
                    server.starttls(context=ssl.create_default_context())
                if self.user:
                    server.login(self.user, self.password)
                server.send_message(message)
        except Exception:  # fronteira da integração: qualquer falha vira log, nunca erro da requisição
            logger.exception("Falha ao enviar e-mail para %s", to)
            return False
        logger.info("E-mail enviado para %s", to)
        return True

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        return self.send_email(user.email, subject, body)
