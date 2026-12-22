"""Auth tests that work without the database."""


def get_csrf_token(client):
    """Ask the app for a CSRF token, like the frontend does."""
    response = client.get("/api/auth/csrf")
    return response.get_json()["csrf_token"]


def test_health_returns_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"


def test_csrf_route_returns_token(client):
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    assert response.get_json()["csrf_token"]


def test_logout_without_csrf_token_is_rejected(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 400
    assert response.get_json()["error"] == "csrf_failed"


def test_logout_without_login_returns_401(client):
    token = get_csrf_token(client)
    response = client.post(
        "/api/auth/logout", headers={"X-CSRFToken": token}
    )
    assert response.status_code == 401
    assert response.get_json() == {
        "error": "unauthorized",
        "message": "Login required.",
    }
