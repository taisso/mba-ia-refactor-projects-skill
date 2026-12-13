"""Composition root: config, banco, serviços, middlewares e rotas."""
import logging
from dataclasses import asdict

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import Settings, load_settings
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes


def create_app(settings: Settings | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config.update(asdict(settings))
    CORS(app)

    app.extensions["notifier"] = NotificationService()
    database.init_app(app)
    register_error_handlers(app)

    for module in (produto_routes, usuario_routes, pedido_routes, relatorio_routes, sistema_routes):
        app.register_blueprint(module.bp)

    return app
