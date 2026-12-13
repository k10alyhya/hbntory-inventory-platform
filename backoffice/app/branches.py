"""Branch list for the admin screen (choose a branch for an employee)."""
from flask import Blueprint, jsonify
from sqlalchemy import select

from app.db.models import Branch
from app.db_session import get_db
from app.permissions import admin_required

branches_bp = Blueprint("branches", __name__, url_prefix="/api/branches")


@branches_bp.get("")
@admin_required
def list_branches():
    """List branch ids and names (admin only)."""
    query = select(Branch).order_by(Branch.id)
    branches = get_db().scalars(query).all()
    return jsonify(
        branches=[{"id": b.id, "name": b.name} for b in branches]
    )
