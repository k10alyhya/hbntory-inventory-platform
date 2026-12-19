import bcrypt
from sqlalchemy import select

from fixtures import LAPTOP, PASSWORD, User, csrf, login, qa_app, stock_quantity


def test_employee_add_is_persisted_only_for_the_assigned_branch(qa_app):
    app, sessions = qa_app
    with app.test_client() as client:
        assert login(client, "qa-employee").get_json()["user"]["branch"]["name"] == "Hasa"
        result = client.post(f"/api/stock/{LAPTOP}/add", json={"quantity": 3},
                             headers=csrf(client))
        assert result.status_code == 200
        assert result.get_json()["quantity"] == 13
    assert (stock_quantity(sessions, 1), stock_quantity(sessions, 2)) == (13, 4)


def test_excess_removal_does_not_change_persisted_stock(qa_app):
    app, sessions = qa_app
    with app.test_client() as client:
        assert login(client, "qa-employee").status_code == 200
        result = client.post(f"/api/stock/{LAPTOP}/remove", json={"quantity": 11},
                             headers=csrf(client))
        assert result.status_code == 409
    assert (stock_quantity(sessions, 1), stock_quantity(sessions, 2)) == (10, 4)


def test_created_employee_has_a_hash_that_is_not_returned(qa_app):
    app, sessions = qa_app
    with app.test_client() as client:
        assert login(client, "qa-admin").status_code == 200
        result = client.post("/api/users", headers=csrf(client),
                             json={"username":"qa-created","password":PASSWORD,"branch_id":1})
        assert result.status_code == 201
        assert "password_hash" not in result.get_data(as_text=True)
        assert PASSWORD not in result.get_data(as_text=True)
    with sessions() as db:
        employee = db.scalar(select(User).where(User.username == "qa-created"))
        assert employee.password_hash != PASSWORD
        assert bcrypt.checkpw(PASSWORD.encode(), employee.password_hash.encode())


def test_disabling_employee_blocks_login_without_removing_stock(qa_app):
    app, sessions = qa_app
    with app.test_client() as admin:
        assert login(admin, "qa-admin").status_code == 200
        user = next(u for u in admin.get("/api/users").get_json()["users"]
                    if u["username"] == "qa-employee")
        assert admin.delete(f'/api/users/{user["id"]}', headers=csrf(admin)).status_code in (200, 204)
    with app.test_client() as employee:
        assert login(employee, "qa-employee").status_code == 401
    assert stock_quantity(sessions, 1) == 10
