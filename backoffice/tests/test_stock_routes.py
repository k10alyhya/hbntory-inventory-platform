"""Tests for the stock API (BE-04) with a fake catalog and isolated SQLite."""
import bcrypt
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, Stock, User
from app.product_client import CatalogUnavailable

PASSWORD = "fixture-only-password"  # للاختبار فقط، مو حساب حقيقي

# كتالوج وهمي: المنتجات اللي "تعرفها" الخدمة
PRODUCTS = {
    "HB-LAP-1001": {"sku": "HB-LAP-1001", "name": "Laptop"},
    "HB-HDS-5301": {"sku": "HB-HDS-5301", "name": "Headset"},
    "HB-ACC-1212": {"sku": "HB-ACC-1212", "name": "Accessory"},
}


@pytest.fixture
def stock_db(tmp_path, monkeypatch):
    """Temp DB: Hasa (id 1) and Damam (id 2), admin, employee, stock rows."""
    engine = create_engine(f"sqlite:///{tmp_path / 'stock.sqlite'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessions)
    pw_hash = bcrypt.hashpw(
        PASSWORD.encode(), bcrypt.gensalt(rounds=4)
    ).decode()
    with sessions.begin() as db:
        hasa = Branch(name="Hasa")
        damam = Branch(name="Damam")
        db.add_all([
            hasa,
            damam,
            User(username="admin_fixture", password_hash=pw_hash,
                 role="admin"),
            User(username="employee_fixture", password_hash=pw_hash,
                 role="common", branch=hasa),
            Stock(branch=hasa, product_sku="HB-LAP-1001", quantity=10),
            Stock(branch=hasa, product_sku="HB-HDS-5301", quantity=25),
            Stock(branch=damam, product_sku="HB-ACC-1212", quantity=40),
        ])
    yield sessions
    engine.dispose()


@pytest.fixture
def catalog(monkeypatch):
    """Fake Product API. Set catalog["down"] = True to simulate an outage."""
    state = {"down": False}

    def fake_fetch(sku):
        if state["down"]:
            raise CatalogUnavailable()
        return PRODUCTS.get(sku.upper())  # مطابقة مرنة مثل الخدمة الحقيقية

    monkeypatch.setattr("app.stock_routes.fetch_product", fake_fetch)
    return state


def csrf_headers(client):
    result = client.get("/api/auth/csrf")
    return {"X-CSRFToken": result.get_json()["csrf_token"]}


def login(client, username):
    result = client.post(
        "/api/auth/login",
        headers=csrf_headers(client),
        json={"username": username, "password": PASSWORD},
    )
    assert result.status_code == 200


def api(client, method, url, **kwargs):
    return client.open(
        url, method=method, headers=csrf_headers(client), **kwargs
    )


def db_quantity(stock_db, branch_id, sku):
    """Read a quantity straight from the test DB (None if no row)."""
    with stock_db() as db:
        return db.scalar(
            select(Stock.quantity).where(
                Stock.branch_id == branch_id, Stock.product_sku == sku
            )
        )


# ---------- الصلاحيات ----------


def test_stock_requires_login(client, stock_db, catalog):
    assert client.get("/api/stock").status_code == 401
    assert client.get("/api/stock/HB-LAP-1001").status_code == 401


def test_admin_is_forbidden(client, stock_db, catalog):
    login(client, "admin_fixture")
    assert client.get("/api/stock").status_code == 403
    assert client.get("/api/stock/HB-LAP-1001").status_code == 403
    result = api(client, "POST", "/api/stock/HB-LAP-1001/add",
                 json={"quantity": 1})
    assert result.status_code == 403
    assert result.get_json()["error"] == "forbidden"


# ---------- القراءة ----------


def test_list_has_names_and_only_my_branch(client, stock_db, catalog):
    login(client, "employee_fixture")
    body = client.get("/api/stock").get_json()
    assert body["branch"] == {"id": 1, "name": "Hasa"}
    assert body["names_available"] is True
    assert body["items"] == [
        {"sku": "HB-HDS-5301", "name": "Headset", "quantity": 25},
        {"sku": "HB-LAP-1001", "name": "Laptop", "quantity": 10},
    ]  # HB-ACC-1212 في فرع ثاني، ما يظهر


def test_list_when_catalog_down(client, stock_db, catalog):
    catalog["down"] = True
    login(client, "employee_fixture")
    body = client.get("/api/stock").get_json()
    assert body["names_available"] is False
    assert [i["name"] for i in body["items"]] == [None, None]
    assert [i["quantity"] for i in body["items"]] == [25, 10]


def test_get_stock_with_quantity(client, stock_db, catalog):
    login(client, "employee_fixture")
    body = client.get("/api/stock/HB-LAP-1001").get_json()
    assert body == {"sku": "HB-LAP-1001", "name": "Laptop",
                    "quantity": 10, "name_available": True}


def test_get_stock_zero_for_real_product(client, stock_db, catalog):
    # منتج حقيقي لكن فرعي ما عنده منه: صفر وليس 404
    login(client, "employee_fixture")
    result = client.get("/api/stock/HB-ACC-1212")
    assert result.status_code == 200
    assert result.get_json()["quantity"] == 0
    assert result.get_json()["name_available"] is True


def test_get_stock_unknown_sku(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = client.get("/api/stock/NOPE-0000")
    assert result.status_code == 404
    assert result.get_json()["error"] == "product_not_found"


def test_get_stock_when_catalog_down(client, stock_db, catalog):
    catalog["down"] = True
    login(client, "employee_fixture")
    result = client.get("/api/stock/HB-LAP-1001")
    assert result.status_code == 200
    assert result.get_json() == {"sku": "HB-LAP-1001", "name": None,
                                 "quantity": 10, "name_available": False}


# ---------- الإضافة ----------


def test_add_uses_catalog_sku(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/hb-lap-1001/add",
                 json={"quantity": 5})
    assert result.status_code == 200
    # الـ sku المخزّن هو اللي رجع من الكتالوج (بأحرف كبيرة)
    assert result.get_json() == {"sku": "HB-LAP-1001", "quantity": 15}
    assert db_quantity(stock_db, 1, "HB-LAP-1001") == 15


def test_add_creates_row_for_new_product(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-ACC-1212/add",
                 json={"quantity": 3})
    assert result.get_json() == {"sku": "HB-ACC-1212", "quantity": 3}
    # فرع Damam ما تغيّر
    assert db_quantity(stock_db, 2, "HB-ACC-1212") == 40


def test_add_unknown_sku(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/NOPE-0000/add",
                 json={"quantity": 1})
    assert result.status_code == 404
    assert result.get_json()["error"] == "product_not_found"


def test_add_when_catalog_down(client, stock_db, catalog):
    catalog["down"] = True
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-LAP-1001/add",
                 json={"quantity": 5})
    assert result.status_code == 503
    assert result.get_json()["error"] == "product_api_unavailable"
    assert db_quantity(stock_db, 1, "HB-LAP-1001") == 10  # ما تغيّر


@pytest.mark.parametrize("payload", [
    {}, {"quantity": 0}, {"quantity": -1}, {"quantity": "5"},
    {"quantity": True}, {"quantity": 1.5}, {"quantity": 1_000_001},
])
def test_invalid_quantity(client, stock_db, catalog, payload):
    login(client, "employee_fixture")
    for action in ("add", "remove"):
        result = api(client, "POST", f"/api/stock/HB-LAP-1001/{action}",
                     json=payload)
        assert result.status_code == 400
        assert result.get_json()["error"] == "invalid_quantity"
    assert db_quantity(stock_db, 1, "HB-LAP-1001") == 10


# ---------- السحب ----------


def test_remove_stock(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-LAP-1001/remove",
                 json={"quantity": 3})
    assert result.status_code == 200
    assert result.get_json() == {"sku": "HB-LAP-1001", "quantity": 7}


def test_remove_to_exactly_zero(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-LAP-1001/remove",
                 json={"quantity": 10})
    assert result.get_json()["quantity"] == 0
    # بعد الصفر ما يظهر في القائمة
    skus = [i["sku"] for i in client.get("/api/stock").get_json()["items"]]
    assert skus == ["HB-HDS-5301"]


def test_remove_too_much_never_goes_negative(client, stock_db, catalog):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-LAP-1001/remove",
                 json={"quantity": 11})
    assert result.status_code == 409
    assert result.get_json()["error"] == "insufficient_stock"
    assert db_quantity(stock_db, 1, "HB-LAP-1001") == 10  # ما تغيّر


def test_remove_without_stock_row(client, stock_db, catalog):
    # HB-ACC-1212 عند فرع Damam فقط: فرع الموظف ما عنده صف
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/stock/HB-ACC-1212/remove",
                 json={"quantity": 1})
    assert result.status_code == 409
    assert db_quantity(stock_db, 2, "HB-ACC-1212") == 40  # فرع ثاني سليم
