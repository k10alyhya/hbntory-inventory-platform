"""Stock routes for the logged-in employee's branch (API contract s.3)."""
from flask import Blueprint, jsonify, request
from flask_login import current_user
from sqlalchemy import select

from app.db.models import Stock
from app.db.stock import (
    InsufficientStock,
    InvalidQuantity,
    add_stock,
    check_quantity,
    remove_stock,
)
from app.db_session import get_db
from app.errors import APIError
from app.permissions import common_required
from app.product_client import CatalogUnavailable, fetch_product

stock_bp = Blueprint("stock", __name__, url_prefix="/api/stock")

# حد أعلى معقول للكمية، يمنع أرقام ضخمة تكسر SQLite
MAX_QUANTITY = 1_000_000


def read_quantity():
    """Return a valid quantity from the JSON body (400 if invalid)."""
    data = request.get_json(silent=True)
    # الجسم لازم يكون JSON object، وإلا ما فيه كمية
    quantity = data.get("quantity") if isinstance(data, dict) else None
    try:
        check_quantity(quantity)  # رقم صحيح موجب (وما يكون True/False)
    except InvalidQuantity:
        raise APIError(
            "invalid_quantity", "Quantity must be a positive integer.", 400
        )
    if quantity > MAX_QUANTITY:  # بعد التحقق نقدر نقارن بأمان
        raise APIError(
            "invalid_quantity", "Quantity must be a positive integer.", 400
        )
    return quantity


def branch_quantity(session, sku):
    """Quantity of this SKU in the user's branch (0 if no row)."""
    query = select(Stock.quantity).where(
        Stock.branch_id == current_user.branch_id,
        Stock.product_sku == sku,
    )
    return session.scalar(query) or 0


@stock_bp.get("/<sku>")
@common_required
def get_stock(sku):
    """Quantity of one product in my branch (contract s.3)."""
    catalog_up = True
    try:
        product = fetch_product(sku)
    except CatalogUnavailable:
        product = None
        catalog_up = False

    # الكتالوج شغال لكن ما عرف المنتج -> 404 (صف 3 في العقد)
    if catalog_up and product is None:
        raise APIError("product_not_found", "Product not found.", 404)

    # لو المنتج موجود نستخدم الـ sku والاسم اللي رجعهم الكتالوج،
    # وإلا (الكتالوج واقف) نستخدم الـ sku اللي كتبه المستخدم والاسم None
    stored_sku = product["sku"] if product else sku
    name = product["name"] if product else None
    quantity = branch_quantity(get_db(), stored_sku)
    return jsonify(
        sku=stored_sku,
        name=name,
        quantity=quantity,
        name_available=product is not None,
    )


@stock_bp.get("")
@common_required
def list_stock():
    """List my branch products with quantity > 0 (contract s.3)."""
    session = get_db()
    query = (
        select(Stock)
        .where(
            Stock.branch_id == current_user.branch_id,
            Stock.quantity > 0,
        )
        .order_by(Stock.product_sku)
    )
    names_available = True
    items = []
    for row in session.scalars(query).all():
        name = None
        if names_available:  # أول تعطل يوقف باقي الأسئلة للكتالوج
            try:
                product = fetch_product(row.product_sku)
                name = product["name"] if product else None
            except CatalogUnavailable:
                names_available = False
        items.append(
            {"sku": row.product_sku, "name": name, "quantity": row.quantity}
        )
    branch = {"id": current_user.branch.id, "name": current_user.branch.name}
    return jsonify(
        branch=branch, names_available=names_available, items=items
    )


@stock_bp.post("/<sku>/add")
@common_required
def add_product_stock(sku):
    """Add quantity to my branch after checking the SKU (contract s.3)."""
    quantity = read_quantity()  # 400 invalid_quantity
    try:
        product = fetch_product(sku)
    except CatalogUnavailable:
        raise APIError(
            "product_api_unavailable", "Product API is unavailable.", 503
        )
    if product is None:
        raise APIError("product_not_found", "Product not found.", 404)

    # نخزّن الـ sku اللي رجعه الكتالوج، مو اللي كتبه المستخدم
    stored_sku = product["sku"]
    total = add_stock(get_db(), current_user.branch_id, stored_sku, quantity)
    return jsonify(sku=stored_sku, quantity=total)


@stock_bp.post("/<sku>/remove")
@common_required
def remove_product_stock(sku):
    """Remove quantity from my branch, never below zero (contract s.3)."""
    quantity = read_quantity()  # 400 invalid_quantity
    try:
        total = remove_stock(get_db(), current_user.branch_id, sku, quantity)
    except InsufficientStock:
        raise APIError(
            "insufficient_stock", "Not enough stock in this branch.", 409
        )
    return jsonify(sku=sku, quantity=total)
