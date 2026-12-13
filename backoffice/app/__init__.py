"""Backoffice Flask application factory."""
from flask import Flask, jsonify

from app.admin_ui import admin_ui
from app.admin_users import admin_users_bp
from app.auth import auth_bp
from app.branches import branches_bp
from app.config import Config
from app.db_session import close_db
from app.errors import register_error_handlers
from app.extensions import csrf, login_manager
from app.internal_api import internal_bp
from app.inventory_ui import inventory_ui
from app.login_ui import login_ui
from app.stock_routes import stock_bp


def create_app(config_class=Config):
    """Create and configure the Backoffice app."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    login_manager.init_app(app)
    csrf.init_app(app)
    register_error_handlers(app)
    app.teardown_appcontext(close_db)
    app.register_blueprint(admin_ui)
    app.register_blueprint(auth_bp)
    app.register_blueprint(login_ui)
    app.register_blueprint(admin_users_bp)
    app.register_blueprint(branches_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(inventory_ui)
    app.register_blueprint(internal_bp)

    @app.get("/api/health")
    def health():
        """Simple check that the server is running."""
        return jsonify(status="ok")

    return app
