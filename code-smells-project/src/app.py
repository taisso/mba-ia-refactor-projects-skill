"""Composition root: cria a app, carrega config, inicializa banco e serviços, registra rotas e middlewares."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import load_settings
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes


def create_app(overrides=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(load_settings())
    if overrides:
        app.config.update(overrides)

    CORS(app, origins=app.config["CORS_ORIGINS"])

    app.extensions["token_service"] = TokenService(app.config["SECRET_KEY"], app.config["TOKEN_TTL_SECONDS"])
    app.extensions["notification_service"] = NotificationService()

    database.init_app(app)

    for module in (produto_routes, usuario_routes, pedido_routes, relatorio_routes, sistema_routes):
        app.register_blueprint(module.bp)

    register_error_handlers(app)
    return app
