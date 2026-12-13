"""Verify the employee directory with real Flask sign-in and SQLite."""
import bcrypt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, User


@pytest.fixture
def directory_accounts(tmp_path, monkeypatch):
    """Seed two staff roles without changing the shared login manager."""
    engine = create_engine(f"sqlite:///{tmp_path / 'directory.sqlite'}")
    try:
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)
        monkeypatch.setattr(db_session, "SessionLocal", sessions)
        password = "directory-fixture-only"
        password_hash = bcrypt.hashpw(
            password.encode(), bcrypt.gensalt(rounds=4)
        ).decode()
        with sessions.begin() as db:
            db.add_all([
                User(username="directory_admin", password_hash=password_hash,
                     role="admin"),
                User(username="directory_employee",
                     password_hash=password_hash,
                     role="common", branch=Branch(name="Hasa")),
            ])
        yield password
    finally:
        engine.dispose()


def sign_in(client, username, password):
    """Obtain a CSRF token and sign in through the actual login route."""
    csrf = client.get("/api/auth/csrf")
    assert csrf.status_code == 200
    response = client.post(
        "/api/auth/login", json={"username": username, "password": password},
        headers={"X-CSRFToken": csrf.get_json()["csrf_token"]},
    )
    assert response.status_code == 200
    return response.get_json()["user"]


def test_guest_is_redirected_to_sign_in(client):
    """A visitor without a session cannot open the directory."""
    response = client.get("/backoffice/admin/users")
    assert response.status_code == 302
    assert response.location == "/backoffice/login"
    assert client.get("/api/branches").status_code == 401


def test_employee_cannot_open_admin_directory(client, directory_accounts):
    """A signed-in employee cannot access the directory or branch list."""
    user = sign_in(client, "directory_employee", directory_accounts)
    assert user["role"] == "common"
    assert client.get("/backoffice/admin/users").status_code == 403
    assert client.get("/api/branches").status_code == 403
    me = client.get("/api/auth/me").get_json()["user"]
    assert me["branch"] == user["branch"]
    assert me["branch"]["name"] == "Hasa"


def test_admin_can_reach_directory_and_load_assets(client, directory_accounts):
    """A signed-in admin can open the page and fetch branches and assets."""
    assert sign_in(client, "directory_admin",
                   directory_accounts)["role"] == "admin"
    landing = client.get("/backoffice/admin")
    assert landing.status_code == 200
    assert b'href="/backoffice/admin/users"' in landing.data
    response = client.get("/backoffice/admin/users")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert b'id="employee-fields-template"' in response.data
    assert b'id="employee-form"' in response.data
    assert b"admin-preview.js" not in response.data
    for name in ("styles.css", "auth-api.js", "admin-api.js", "admin.js"):
        path = f"/static/admin/{name}"
        assert path.encode() in response.data
        assert client.get(path).status_code == 200
    branches = client.get("/api/branches")
    assert branches.status_code == 200
    assert [item["name"] for item in branches.get_json()["branches"]] == [
        "Hasa",
    ]
