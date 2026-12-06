"""Backoffice Flask application factory."""

from flask import Flask, jsonify

from app.config import Config
from app.errors import register_error_handlers
from app.extensions import csrf, login_manager


def create_app(config_class=Config):
    """Create and configure the Backoffice app. """
    app = Flask(__name__)
    app.config.from_object(config_class)

    login_manager.init_app(app)
    csrf.init_app(app)
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        """Simple check that the server is running."""
        return jsonify(status="ok")

    return app
