"""Test the stock page with real Flask sign-in and temporary SQLite."""
import bcrypt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, User


@pytest.fixture
def stock_accounts(tmp_path, monkeypatch):
    """Seed an admin and an employee assigned to Hasa."""
    engine = create_engine(f"sqlite:///{tmp_path / 'inventory.sqlite'}")
    try:
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)
        monkeypatch.setattr(db_session, "SessionLocal", sessions)
        password = "inventory-fixture-only"
        password_hash = bcrypt.hashpw(
            password.encode(), bcrypt.gensalt(rounds=4)
        ).decode()
        with sessions.begin() as db:
            db.add_all([
                User(username="stock_admin", password_hash=password_hash,
                     role="admin"),
                User(username="stock_employee", password_hash=password_hash,
                     role="common", branch=Branch(name="Hasa")),
            ])
        yield password
    finally:
        engine.dispose()


def sign_in(client, username, password):
    """Sign in through the actual CSRF-protected login route."""
    csrf = client.get("/api/auth/csrf")
    assert csrf.status_code == 200
    response = client.post(
        "/api/auth/login", json={"username": username, "password": password},
        headers={"X-CSRFToken": csrf.get_json()["csrf_token"]},
    )
    assert response.status_code == 200


def test_guest_is_redirected_to_sign_in(client):
    """A request without a session redirects to the staff login."""
    response = client.get("/backoffice/stock")
    assert response.status_code == 302
    assert response.location == "/backoffice/login"


def test_admin_cannot_open_stock_page(client, stock_accounts):
    """An admin session does not grant access to employee stock."""
    sign_in(client, "stock_admin", stock_accounts)
    assert client.get("/backoffice/stock").status_code == 403


def test_employee_can_open_stock_page(client, stock_accounts):
    """An employee gets the stock page and its JavaScript."""
    sign_in(client, "stock_employee", stock_accounts)
    response = client.get("/backoffice/stock")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    path = "/static/inventory/stock.js"
    assert path.encode() in response.data
    assert client.get(path).status_code == 200
