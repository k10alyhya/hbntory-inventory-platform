"""Internal read-only routes for the MCP server (token required)."""
import hmac
import logging

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import select

from app.db.models import Branch, Stock
from app.db_session import get_db
from app.errors import APIError

logger = logging.getLogger(__name__)
internal_bp = Blueprint("internal", __name__, url_prefix="/internal")


@internal_bp.before_request
def check_internal_request():
    """Log the request ID and check the internal token."""
    request_id = request.headers.get("X-Request-ID", "-")
    logger.info("%s %s id=%s", request.method, request.path, request_id)

    header = request.headers.get("Authorization", "")
    token = header[7:] if header.startswith("Bearer ") else ""
    expected = current_app.config["INTERNAL_API_TOKEN"]
    if not expected or not hmac.compare_digest(
        token.encode(), expected.encode()
    ):
        raise APIError("unauthorized", "Missing or invalid token.", 401)


@internal_bp.get("/branches")
def list_branches():
    """List all branches (id and name only)."""
    query = select(Branch).order_by(Branch.id)
    branches = get_db().scalars(query).all()
    return jsonify(
        branches=[{"id": b.id, "name": b.name} for b in branches]
    )


@internal_bp.get("/stock/product/<sku>")
def stock_by_product(sku):
    """Branches that have this product with quantity > 0."""
    query = (
        select(Branch.id, Branch.name, Stock.quantity)
        .join(Stock, Stock.branch_id == Branch.id)
        .where(Stock.product_sku == sku, Stock.quantity > 0)
        .order_by(Branch.id)
    )
    rows = get_db().execute(query).all()
    return jsonify(
        sku=sku,
        branches=[
            {"branch_id": r.id, "branch_name": r.name, "quantity": r.quantity}
            for r in rows
        ],
    )


@internal_bp.get("/stock/branch/<int:branch_id>")
def stock_by_branch(branch_id):
    """Products of one branch with quantity > 0."""
    session = get_db()
    branch = session.get(Branch, branch_id)
    if branch is None:
        raise APIError("branch_not_found", "Branch not found.", 404)
    query = (
        select(Stock.product_sku, Stock.quantity)
        .where(Stock.branch_id == branch_id, Stock.quantity > 0)
        .order_by(Stock.product_sku)
    )
    rows = session.execute(query).all()
    return jsonify(
        branch={"id": branch.id, "name": branch.name},
        items=[{"sku": r.product_sku, "quantity": r.quantity} for r in rows],
    )
