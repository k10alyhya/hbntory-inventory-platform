"""Tests for the admin users API (BE-03) with an isolated SQLite DB."""
import bcrypt
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import db_session
from app.db.models import Base, Branch, User

PASSWORD = "fixture-only-password"  # للاختبار فقط، مو حساب حقيقي


@pytest.fixture
def users_db(tmp_path, monkeypatch):
    """Temp DB with 2 branches, an admin and an employee."""
    engine = create_engine(f"sqlite:///{tmp_path / 'users.sqlite'}")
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
        ])
    yield sessions
    engine.dispose()


def csrf_headers(client):
    """Get a fresh CSRF token as the header the API expects."""
    result = client.get("/api/auth/csrf")
    return {"X-CSRFToken": result.get_json()["csrf_token"]}


def login(client, username):
    """Log in with the fixture password."""
    result = client.post(
        "/api/auth/login",
        headers=csrf_headers(client),
        json={"username": username, "password": PASSWORD},
    )
    assert result.status_code == 200


def api(client, method, url, **kwargs):
    """Send a request with a fresh CSRF header."""
    return client.open(
        url, method=method, headers=csrf_headers(client), **kwargs
    )


def user_id(users_db, username):
    """Read a user's id straight from the test DB."""
    with users_db() as db:
        return db.scalar(select(User.id).where(User.username == username))


# ---------- القائمة ----------


def test_list_requires_login(client, users_db):
    result = client.get("/api/users")
    assert result.status_code == 401
    assert result.get_json()["error"] == "unauthorized"


def test_list_forbidden_for_employee(client, users_db):
    login(client, "employee_fixture")
    result = client.get("/api/users")
    assert result.status_code == 403
    assert result.get_json()["error"] == "forbidden"


def test_admin_lists_only_common_users(client, users_db):
    login(client, "admin_fixture")
    result = client.get("/api/users")
    assert result.status_code == 200
    users = result.get_json()["users"]
    assert [u["username"] for u in users] == ["employee_fixture"]
    assert users[0]["branch"] == {"id": 1, "name": "Hasa"}
    assert "password_hash" not in result.get_data(as_text=True)


# ---------- الإنشاء ----------


def test_create_user(client, users_db):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json={
        "username": "new_user", "password": PASSWORD, "branch_id": 2,
    })
    assert result.status_code == 201
    user = result.get_json()["user"]
    assert user["username"] == "new_user"
    assert user["role"] == "common"
    assert user["branch"] == {"id": 2, "name": "Damam"}
    assert "password" not in result.get_data(as_text=True)


def test_create_ignores_role_in_body(client, users_db):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json={
        "username": "sneaky", "password": PASSWORD, "branch_id": 1,
        "role": "admin",
    })
    assert result.status_code == 201
    assert result.get_json()["user"]["role"] == "common"


def test_create_duplicate_username(client, users_db):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json={
        "username": "employee_fixture", "password": PASSWORD,
        "branch_id": 1,
    })
    assert result.status_code == 409
    assert result.get_json()["error"] == "username_taken"


def test_create_unknown_branch(client, users_db):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json={
        "username": "new_user", "password": PASSWORD, "branch_id": 999,
    })
    assert result.status_code == 404
    assert result.get_json()["error"] == "branch_not_found"


@pytest.mark.parametrize("payload", [
    {"username": "ab", "password": PASSWORD, "branch_id": 1},
    {"username": "new_user", "password": "short", "branch_id": 1},
    {"username": "new_user", "password": PASSWORD, "branch_id": "1"},
    {"username": "new_user", "password": PASSWORD, "branch_id": True},
    {"username": "new_user", "password": PASSWORD},
])
def test_create_invalid_input(client, users_db, payload):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json=payload)
    assert result.status_code == 400
    assert result.get_json()["error"] == "invalid_input"


def test_create_forbidden_for_employee(client, users_db):
    login(client, "employee_fixture")
    result = api(client, "POST", "/api/users", json={
        "username": "new_user", "password": PASSWORD, "branch_id": 1,
    })
    assert result.status_code == 403


# ---------- التعديل ----------


def test_update_username_and_branch(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json={
        "username": "renamed", "branch_id": 2,
    })
    assert result.status_code == 200
    user = result.get_json()["user"]
    assert user["username"] == "renamed"
    assert user["branch"]["name"] == "Damam"


def test_update_password_changes_hash(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json={
        "password": "another-password-1",
    })
    assert result.status_code == 200
    with users_db() as db:
        stored = db.get(User, uid).password_hash
    assert bcrypt.checkpw(b"another-password-1", stored.encode())


def test_update_requires_a_field(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json={})
    assert result.status_code == 400
    assert result.get_json()["error"] == "invalid_input"


def test_update_taken_username(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json={
        "username": "admin_fixture",
    })
    assert result.status_code == 409


def test_update_admin_is_forbidden(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "admin_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json={
        "username": "hacker",
    })
    assert result.status_code == 403
    assert result.get_json()["error"] == "forbidden"


def test_update_missing_user(client, users_db):
    login(client, "admin_fixture")
    result = api(client, "PATCH", "/api/users/9999", json={
        "username": "nobody",
    })
    assert result.status_code == 404
    assert result.get_json()["error"] == "user_not_found"


# ---------- الحذف المنطقي ----------


def test_delete_is_soft_and_blocks_login(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    assert api(client, "DELETE", f"/api/users/{uid}").status_code == 200
    # الصف باقي في القاعدة، بس deleted_at له قيمة
    with users_db() as db:
        assert db.get(User, uid).deleted_at is not None
    # ما يظهر في القائمة
    assert client.get("/api/users").get_json()["users"] == []
    # وما يقدر يسجل دخول
    api(client, "POST", "/api/auth/logout")
    result = client.post(
        "/api/auth/login",
        headers=csrf_headers(client),
        json={"username": "employee_fixture", "password": PASSWORD},
    )
    assert result.status_code == 401


def test_delete_twice_and_admin(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    assert api(client, "DELETE", f"/api/users/{uid}").status_code == 200
    assert api(client, "DELETE", f"/api/users/{uid}").status_code == 404
    admin_id = user_id(users_db, "admin_fixture")
    assert api(client, "DELETE", f"/api/users/{admin_id}").status_code == 403


def test_deleted_username_stays_taken(client, users_db):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    api(client, "DELETE", f"/api/users/{uid}")
    result = api(client, "POST", "/api/users", json={
        "username": "employee_fixture", "password": PASSWORD,
        "branch_id": 1,
    })
    assert result.status_code == 409


# ---------- قائمة الفروع (للأدمن فقط) ----------


def test_list_branches_requires_login(client, users_db):
    result = client.get("/api/branches")
    assert result.status_code == 401


def test_list_branches_forbidden_for_employee(client, users_db):
    login(client, "employee_fixture")
    result = client.get("/api/branches")
    assert result.status_code == 403
    assert result.get_json()["error"] == "forbidden"


def test_list_branches_for_admin(client, users_db):
    login(client, "admin_fixture")
    result = client.get("/api/branches")
    assert result.status_code == 200
    branches = result.get_json()["branches"]
    assert branches == [
        {"id": 1, "name": "Hasa"},
        {"id": 2, "name": "Damam"},
    ]


# ---------- جسم الطلب JSON بس مو object ----------


@pytest.mark.parametrize("body", [["a"], 5, "text", None])
def test_create_non_object_json(client, users_db, body):
    login(client, "admin_fixture")
    result = api(client, "POST", "/api/users", json=body)
    assert result.status_code == 400


@pytest.mark.parametrize("body", [["a"], 5, "text"])
def test_update_non_object_json(client, users_db, body):
    login(client, "admin_fixture")
    uid = user_id(users_db, "employee_fixture")
    result = api(client, "PATCH", f"/api/users/{uid}", json=body)
    assert result.status_code == 400


# ---------- ترتيب القائمة ----------


def test_list_users_ordered_by_id(client, users_db):
    login(client, "admin_fixture")
    for name in ("user_b", "user_a"):
        api(client, "POST", "/api/users", json={
            "username": name, "password": PASSWORD, "branch_id": 1,
        })
    users = client.get("/api/users").get_json()["users"]
    ids = [u["id"] for u in users]
    assert len(ids) == 3
    assert ids == sorted(ids)
