from types import SimpleNamespace

import pytest
from flask import request

from app import create_app
from app.config import TestingConfig


@pytest.fixture
def client():
    app = create_app(TestingConfig)

    @app.login_manager.request_loader
    def load_test_user(req):
        role = request.headers.get("X-Test-Role")
        if role:
            return SimpleNamespace(is_authenticated=True, role=role)

    return app.test_client()


def test_guest_is_redirected_to_sign_in(client):
    response = client.get("/backoffice/admin/users")
    assert response.status_code == 302
    assert response.location == "/backoffice/login"


def test_employee_cannot_open_admin_directory(client):
    response = client.get("/backoffice/admin/users", headers={"X-Test-Role": "common"})
    assert response.status_code == 403


def test_admin_can_reach_directory_and_load_assets(client):
    headers = {"X-Test-Role": "admin"}
    landing = client.get("/backoffice/admin", headers=headers)
    assert landing.status_code == 200
    assert b'href="/backoffice/admin/users"' in landing.data
    response = client.get("/backoffice/admin/users", headers=headers)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert b'id="employee-fields-template"' in response.data
    assert b'id="employee-form"' in response.data
    assert b"admin-preview.js" not in response.data
    for name in ("styles.css", "auth-api.js", "admin-api.js", "admin.js"):
        path = f"/static/admin/{name}"
        assert path.encode() in response.data
        assert client.get(path).status_code == 200
