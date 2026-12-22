"""Staff page routes; authentication requests stay in the auth blueprint."""
from flask import (
    Blueprint, abort, make_response, redirect, render_template, url_for
)
from flask_login import current_user

login_ui = Blueprint("login_ui", __name__)


def _screen(manage_users_url=None):
    """Render the staff screen without caching session content."""
    response = make_response(render_template(
        "backoffice/login.html", manage_users_url=manage_users_url
    ))
    response.headers["Cache-Control"] = "no-store"
    return response


@login_ui.get("/backoffice/login")
def login_page():
    """Show sign-in or redirect an authenticated staff member."""
    if current_user.is_authenticated:
        if current_user.role == "admin":
            return redirect(url_for(".admin_page"))
        if current_user.role == "common":
            return redirect(url_for(".employee_page"))
    return _screen()


def _staff_screen(role, manage_users_url=None):
    """Require sign-in and the matching role to show the page."""
    if not current_user.is_authenticated:
        return redirect(url_for(".login_page"))
    if current_user.role != role:
        abort(403)
    return _screen(manage_users_url)


@login_ui.get("/backoffice/admin")
def admin_page():
    """Show the admin screen to an administrator."""
    return _staff_screen("admin", url_for("admin_ui.users_page"))


@login_ui.get("/backoffice/employee")
def employee_page():
    """Show the employee screen to a common user."""
    return _staff_screen("common")
