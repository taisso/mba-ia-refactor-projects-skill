"""Composition root. Start: `python app.py` (ou `flask --app app run`)."""
import logging
import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  (registra os models no metadata antes do create_all)
from config.settings import load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_blueprints
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings=None):
    load_dotenv()
    logging.basicConfig(
        level=os.environ.get('LOG_LEVEL', 'INFO').upper(),
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.SECRET_KEY,
        SQLALCHEMY_DATABASE_URI=settings.DATABASE_URL,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        ADMIN_TOKEN=settings.ADMIN_TOKEN,
        HOST=settings.HOST,
        PORT=settings.PORT,
        DEBUG=settings.DEBUG,
    )
    app.extensions['token_service'] = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    app.extensions['notification_service'] = NotificationService(
        settings.SMTP_HOST, settings.SMTP_PORT, settings.SMTP_USER, settings.SMTP_PASSWORD,
    )

    CORS(app)
    db.init_app(app)
    register_error_handlers(app)
    register_blueprints(app)

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    application = create_app()
    application.run(
        host=application.config['HOST'],
        port=application.config['PORT'],
        debug=application.config['DEBUG'],
    )
