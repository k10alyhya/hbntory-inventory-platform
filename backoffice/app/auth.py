"""Authentication routes: CSRF token, login, me, logout."""
from flask import Blueprint, jsonify
from flask_wtf.csrf import generate_csrf

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.get("/csrf")
def csrf_token():
    """Give the frontend a CSRF token for its next change request."""
    return jsonify(csrf_token=generate_csrf())
