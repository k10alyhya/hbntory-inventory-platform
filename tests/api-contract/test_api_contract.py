"""Five happy paths and five fixed exploratory API cases against the local Flask test client."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integration"))
from fixtures import CABLE, LAPTOP, login, qa_app


def test_happy_health(qa_app):
    response = qa_app[0].test_client().get("/api/health")
    assert response.status_code == 200 and response.get_json()["status"] == "ok"


def test_happy_login(qa_app):
    response = login(qa_app[0].test_client(), "qa-admin")
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "admin"


def test_happy_current_user(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        response = client.get("/api/auth/me")
        assert response.status_code == 200
        assert response.get_json()["user"]["branch"]["name"] == "Hasa"


def test_happy_admin_users(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-admin").status_code == 200
        response = client.get("/api/users")
        assert response.status_code == 200
        assert {u["username"] for u in response.get_json()["users"]} == {"qa-employee", "qa-other"}
        assert all("password_hash" not in u for u in response.get_json()["users"])


def test_happy_employee_stock(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        response = client.get(f"/api/stock/{LAPTOP}")
        assert response.status_code == 200 and response.get_json()["quantity"] == 10


def note(response, label):
    body = response.get_json(silent=True)
    print(f"{label}: HTTP {response.status_code}; {body}")
    assert response.is_json
    return body


def test_explore_lowercase_sku(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        response = client.get(f"/api/stock/{LAPTOP.lower()}")
        body = note(response, "Lowercase SKU")
        assert response.status_code == 200 and body["sku"] == LAPTOP and body["quantity"] == 10


def test_explore_known_sku_with_zero_in_my_branch(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        response = client.get(f"/api/stock/{CABLE}")
        body = note(response, "Known catalog item absent from Hasa stock")
        assert response.status_code == 200 and body["quantity"] == 0


def test_explore_unknown_sku(qa_app):
    with qa_app[0].test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        response = client.get("/api/stock/HB-FAKE-0000")
        body = note(response, "Unknown catalog SKU")
        assert response.status_code == 404 and body["error"] == "product_not_found"


def test_explore_trailing_slash(qa_app):
    response = qa_app[0].test_client().get("/api/health/")
    note(response, "Health with a trailing slash")
    # Not specified by the project contract; record rather than pin a code.
    assert response.status_code < 500


def test_explore_extra_query_parameter(qa_app):
    response = qa_app[0].test_client().get("/api/health?qa_probe=1")
    note(response, "Health with an extra query parameter")
    # Not specified by the project contract; record rather than pin a code.
    assert response.status_code < 500
