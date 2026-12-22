"""Tests for the internal read-only API (BE-05)."""
import logging

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, Stock, User

TOKEN = "test-internal-token"  # نفس قيمة TestingConfig
AUTH = {"Authorization": f"Bearer {TOKEN}"}
PATHS = [
    "/internal/branches",
    "/internal/stock/product/HB-LAP-1001",
    "/internal/stock/branch/1",
]


@pytest.fixture
def internal_db(tmp_path, monkeypatch):
    """Temp DB: Hasa (id 1), Damam (id 2), stock rows and one user."""
    engine = create_engine(f"sqlite:///{tmp_path / 'internal.sqlite'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessions)
    with sessions.begin() as db:
        hasa = Branch(name="Hasa")
        damam = Branch(name="Damam")
        db.add_all([
            hasa,
            damam,
            User(username="secret_employee", password_hash="x",
                 role="common", branch=hasa),
            Stock(branch=hasa, product_sku="HB-LAP-1001", quantity=10),
            Stock(branch=hasa, product_sku="HB-HDS-5301", quantity=25),
            Stock(branch=hasa, product_sku="HB-ZERO-0001", quantity=0),
            Stock(branch=damam, product_sku="HB-LAP-1001", quantity=4),
        ])
    yield sessions
    engine.dispose()


# ---------- التوكن ----------


@pytest.mark.parametrize("path", PATHS)
def test_missing_or_wrong_token(client, internal_db, path):
    bad_headers = [
        {},
        {"Authorization": "Bearer wrong"},
        {"Authorization": TOKEN},  # بدون كلمة Bearer
    ]
    for headers in bad_headers:
        result = client.get(path, headers=headers)
        assert result.status_code == 401
        assert result.get_json()["error"] == "unauthorized"


def test_server_without_token_rejects_everyone(
    client, internal_db, monkeypatch
):
    monkeypatch.setitem(client.application.config, "INTERNAL_API_TOKEN", "")
    # حتى الطلب بدون توكن (فاضي = فاضي) لازم يُرفض
    assert client.get("/internal/branches").status_code == 401
    result = client.get("/internal/branches", headers={
        "Authorization": "Bearer "
    })
    assert result.status_code == 401


def test_request_id_is_logged(client, internal_db, caplog):
    headers = {**AUTH, "X-Request-ID": "test123"}
    with caplog.at_level(logging.INFO, logger="app.internal_api"):
        client.get("/internal/branches", headers=headers)
    assert "id=test123" in caplog.text


# ---------- المسارات ----------


def test_branches(client, internal_db):
    result = client.get("/internal/branches", headers=AUTH)
    assert result.status_code == 200
    assert result.get_json() == {"branches": [
        {"id": 1, "name": "Hasa"},
        {"id": 2, "name": "Damam"},
    ]}


def test_stock_by_product(client, internal_db):
    result = client.get("/internal/stock/product/HB-LAP-1001", headers=AUTH)
    assert result.status_code == 200
    assert result.get_json() == {
        "sku": "HB-LAP-1001",
        "branches": [
            {"branch_id": 1, "branch_name": "Hasa", "quantity": 10},
            {"branch_id": 2, "branch_name": "Damam", "quantity": 4},
        ],
    }


@pytest.mark.parametrize("sku", ["HB-ZERO-0001", "NOPE-0000"])
def test_stock_by_product_empty_list(client, internal_db, sku):
    # كمية صفر أو منتج غير موجود: 200 وقائمة فاضية
    result = client.get(f"/internal/stock/product/{sku}", headers=AUTH)
    assert result.status_code == 200
    assert result.get_json() == {"sku": sku, "branches": []}


def test_stock_by_branch(client, internal_db):
    result = client.get("/internal/stock/branch/1", headers=AUTH)
    assert result.status_code == 200
    # مرتبة بالـ sku، والكمية صفر مستبعدة
    assert result.get_json() == {
        "branch": {"id": 1, "name": "Hasa"},
        "items": [
            {"sku": "HB-HDS-5301", "quantity": 25},
            {"sku": "HB-LAP-1001", "quantity": 10},
        ],
    }


def test_stock_by_unknown_branch(client, internal_db):
    result = client.get("/internal/stock/branch/999", headers=AUTH)
    assert result.status_code == 404
    assert result.get_json()["error"] == "branch_not_found"


# ---------- لا بيانات مستخدمين ----------


@pytest.mark.parametrize("path", PATHS)
def test_no_user_data_in_responses(client, internal_db, path):
    text = client.get(path, headers=AUTH).get_data(as_text=True)
    assert "secret_employee" not in text
    assert "username" not in text
    assert "password" not in text
