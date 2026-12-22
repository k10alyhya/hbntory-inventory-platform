"""Render the inventory workspace for signed-in branch employees."""
from flask import (
    Blueprint, abort, make_response, redirect, render_template, url_for
)
from flask_login import current_user

inventory_ui = Blueprint("inventory_ui", __name__)


@inventory_ui.get("/backoffice/stock")
def stock_page():
    """Open the stock screen without caching employee-specific content."""
    if not current_user.is_authenticated:
        return redirect(url_for("login_ui.login_page"))
    if current_user.role != "common":
        abort(403)
    response = make_response(render_template("inventory/stock.html"))
    response.headers["Cache-Control"] = "no-store"
    return response
