"""Exercise the Flask routes behind the login screen with isolated SQLite."""
import bcrypt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, User


@pytest.fixture
def login_data(tmp_path, monkeypatch):
    """Seed a temporary database with both staff roles."""
    engine = create_engine(f"sqlite:///{tmp_path / 'login.sqlite'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessions)
    password = "fixture-only-password"
    pw_hash = bcrypt.hashpw(
        password.encode(), bcrypt.gensalt(rounds=4)
    ).decode()
    with sessions.begin() as db:
        branch = Branch(name="Hasa")
        db.add_all([
            User(username="admin_fixture", password_hash=pw_hash,
                 role="admin"),
            User(username="employee_fixture", password_hash=pw_hash,
                 role="common", branch=branch),
        ])
    yield password
    engine.dispose()


@pytest.mark.parametrize("role,username,branch", [
    ("admin", "admin_fixture", None),
    ("common", "employee_fixture", "Hasa"),
])
def test_login_session_and_logout(client, login_data, role, username, branch):
    """Check page access, session state, and sign-out for each role."""

    def csrf():
        """Return a CSRF header for the current test session."""
        result = client.get("/api/auth/csrf")
        assert result.status_code == 200
        return {"X-CSRFToken": result.get_json()["csrf_token"]}

    assert client.get("/backoffice/login").status_code == 200
    for view in ("admin", "employee"):
        response = client.get(f"/backoffice/{view}")
        assert response.location == "/backoffice/login"
    assert client.get("/api/auth/me").status_code == 401
    wrong = client.post("/api/auth/login", headers=csrf(),
                        json={"username": username, "password": "wrong"})
    assert wrong.status_code == 401
    assert wrong.get_json()["error"] == "invalid_credentials"

    login = client.post("/api/auth/login", headers=csrf(),
                        json={"username": username, "password": login_data})
    assert login.status_code == 200
    user = login.get_json()["user"]
    assert user["role"] == role
    assert ("password_hash" not in user and "password" not in user)
    assert (user["branch"]["name"] if user["branch"] else None) == branch

    destination = (
        "/backoffice/admin" if role == "admin" else "/backoffice/employee"
    )
    other = "/backoffice/employee" if role == "admin" else "/backoffice/admin"
    assert client.get("/backoffice/login").location == destination
    page = client.get(destination)
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"
    assert client.get(other).status_code == 403
    assert client.get("/api/auth/me").get_json()["user"] == user
    assert client.post("/api/auth/logout", headers=csrf()).status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get(destination).location == "/backoffice/login"
