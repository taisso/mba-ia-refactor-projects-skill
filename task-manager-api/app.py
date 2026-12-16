"""Composition root: cria a app, carrega config, inicializa banco, services, rotas e middlewares.

Start: `python app.py` (ou `flask --app app run`, que usa create_app()).
"""
import logging

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from config.settings import load_settings, server_options
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.notification_service import NotificationService


def create_app(config_overrides=None, notifier=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(load_settings())
    if config_overrides:
        app.config.update(config_overrides)

    logging.basicConfig(level=app.config["LOG_LEVEL"], format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    CORS(app, origins=app.config["CORS_ORIGINS"])
    db.init_app(app)
    app.extensions["notifier"] = notifier or NotificationService.from_config(app.config)

    for blueprint in (system_bp, task_bp, user_bp, report_bp, category_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        import models  # noqa: F401  (registra as tabelas)
        db.create_all()
    return app


if __name__ == "__main__":
    load_dotenv()
    create_app().run(**server_options())
