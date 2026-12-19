"""Composition root: cria a app, carrega config, inicializa banco, serviços, middlewares e rotas."""
import logging

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(overrides=None, notification_service=None):
    """`overrides` substitui chaves de config (ex.: banco de teste); serviços podem ser injetados."""
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(load_settings())
    if overrides:
        app.config.update(overrides)

    CORS(app)
    db.init_app(app)

    app.extensions["token_service"] = TokenService(app.config["SECRET_KEY"], app.config["TOKEN_TTL_SECONDS"])
    app.extensions["notification_service"] = notification_service or NotificationService.from_config(app.config)

    register_error_handlers(app)
    for blueprint in (system_bp, task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)

    with app.app_context():
        db.create_all()  # os models já foram registrados pelos imports das rotas/controllers

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        debug=application.config["DEBUG"],
        host=application.config["HOST"],
        port=application.config["PORT"],
    )
