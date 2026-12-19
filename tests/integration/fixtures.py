"""QA-only Flask application and disposable database. Never uses app SQLite."""
import os
from pathlib import Path
import sys

import bcrypt
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(os.environ["HBNTORY_APP_ROOT"]) / "backoffice"))
from app import create_app, db_session
from app.config import TestingConfig
from app.db.models import Base, Branch, Stock, User

PASSWORD = "qa-fixture-password"
LAPTOP = "HB-LAP-1001"
CABLE = "HB-ACC-1212"


@pytest.fixture
def qa_app(tmp_path, monkeypatch):
    engine = create_engine(URL.create("sqlite", database=str(tmp_path / "qa.sqlite")))

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

    sessions = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessions)
    catalog = {LAPTOP: "Fixture Laptop", CABLE: "Fixture Cable"}
    monkeypatch.setattr(
        "app.stock_routes.fetch_product",
        lambda sku: {"sku": sku.upper(), "name": catalog[sku.upper()]}
        if sku.upper() in catalog else None,
    )
    password_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
    with sessions.begin() as db:
        hasa = Branch(id=1, name="Hasa")
        damam = Branch(id=2, name="Damam")
        db.add_all([
            hasa, damam,
            User(username="qa-admin", password_hash=password_hash, role="admin"),
            User(username="qa-employee", password_hash=password_hash, role="common", branch=hasa),
            User(username="qa-other", password_hash=password_hash, role="common", branch=damam),
            Stock(branch=hasa, product_sku=LAPTOP, quantity=10),
            Stock(branch=damam, product_sku=LAPTOP, quantity=4),
            Stock(branch=damam, product_sku=CABLE, quantity=40),
        ])
    yield create_app(TestingConfig), sessions
    engine.dispose()


def csrf(client):
    return {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["csrf_token"]}


def login(client, username, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password},
                       headers=csrf(client))


def stock_quantity(sessions, branch_id, sku=LAPTOP):
    with sessions() as db:
        row = db.get(Stock, (branch_id, sku))
        return row.quantity if row else None
