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


def user_to_dict(user):
    """The user fields the frontend needs (never the password hash)."""
    branch = None
    if user.branch is not None:
        branch = {"id": user.branch.id, "name": user.branch.name}
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "branch": branch,
    }


@auth_bp.get("/csrf")
def csrf_token():
    """Give the frontend a CSRF token for its next change request."""
    return jsonify(csrf_token=generate_csrf())


@auth_bp.post("/login")
def login():
    """Check the username and password, then start a session."""
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        raise APIError(
            "invalid_input", "Username and password are required.", 400
        )
    if not username or not password:
        raise APIError(
            "invalid_input", "Username and password are required.", 400
        )

    user = get_db().scalar(select(User).where(User.username == username))
    if (
        user is None
        or not user.is_active
        or not bcrypt.checkpw(password.encode(), user.password_hash.encode())
    ):
        raise APIError(
            "invalid_credentials", "Wrong username or password.", 401
        )

    login_user(user)
    return jsonify(user=user_to_dict(user))


@auth_bp.get("/me")
@login_required
def me():
    """Return the logged-in user, so the frontend knows which page to open."""
    return jsonify(user=user_to_dict(current_user))


@auth_bp.post("/logout")
@login_required
def logout():
    """End the current user's session."""
    logout_user()
    return jsonify(message="Logged out")
