"""Staff page routes; authentication requests stay in the auth blueprint."""
from flask import Blueprint, abort, make_response, redirect, render_template, url_for
from flask_login import current_user

login_ui = Blueprint("login_ui", __name__)


def _screen():
    response = make_response(render_template("backoffice/login.html"))
    response.headers["Cache-Control"] = "no-store"
    return response


@login_ui.get("/backoffice/login")
def login_page():
    if current_user.is_authenticated:
        if current_user.role == "admin":
            return redirect(url_for(".admin_page"))
        if current_user.role == "common":
            return redirect(url_for(".employee_page"))
    return _screen()


def _staff_screen(role):
    if not current_user.is_authenticated:
        return redirect(url_for(".login_page"))
    if current_user.role != role:
        abort(403)
    return _screen()


@login_ui.get("/backoffice/admin")
def admin_page():
    return _staff_screen("admin")


@login_ui.get("/backoffice/employee")
def employee_page():
    return _staff_screen("common")
