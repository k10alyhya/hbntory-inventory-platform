"""Authentication routes: CSRF token, login, me, logout."""
import bcrypt
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf.csrf import generate_csrf
from sqlalchemy import select

from app.db.models import User
from app.db_session import get_db
from app.errors import APIError
from app.extensions import login_manager

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@login_manager.user_loader
def load_user(user_id):
    """Load the logged-in user, or None if missing or deleted."""
    user = get_db().get(User, int(user_id))
    if user is None or not user.is_active:
        return None
    return user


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
