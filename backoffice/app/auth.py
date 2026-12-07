"""Authentication routes: CSRF token, login, me, logout."""
from flask import Blueprint, jsonify
from flask_login import login_required, logout_user
from flask_wtf.csrf import generate_csrf

from app.errors import APIError
from app.extensions import login_manager

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@login_manager.user_loader
def load_user(user_id):
    """Temporary: returns no user until DB-01 is merged."""
    return None


@login_manager.unauthorized_handler
def unauthorized():
    """Return the contract's 401 JSON instead of a redirect."""
    raise APIError("unauthorized", "Login required.", 401)


@auth_bp.get("/csrf")
def csrf_token():
    """Give the frontend a CSRF token for its next change request."""
    return jsonify(csrf_token=generate_csrf())


@auth_bp.post("/logout")
@login_required
def logout():
    """End the current user's session."""
    logout_user()
    return jsonify(message="Logged out")
