"""Employee management page for administrators."""
from flask import Blueprint, abort, make_response, redirect, render_template, url_for
from flask_login import current_user

admin_ui = Blueprint("admin_ui", __name__)


@admin_ui.get("/backoffice/admin/users")
def users_page():
    if not current_user.is_authenticated:
        return redirect(url_for("login_ui.login_page"))
    if current_user.role != "admin":
        abort(403)
    response = make_response(render_template("admin/users.html"))
    response.headers["Cache-Control"] = "no-store"
    return response
