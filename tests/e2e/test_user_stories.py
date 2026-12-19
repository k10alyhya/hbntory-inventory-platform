"""Browser acceptance checks with Playwright. Visitor tests opt in to local BE-07."""
import os
from pathlib import Path
import re
import sys
from threading import Thread
from urllib.parse import urlparse

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integration"))
from fixtures import CABLE, LAPTOP, PASSWORD, qa_app, stock_quantity


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as runner:
        executable = os.environ.get("CHROMIUM")
        options = {"executable_path": executable} if executable else {}
        options["args"] = ["--disable-gpu", "--no-sandbox"] if os.getenv("HBNTORY_CHROMIUM_NO_SANDBOX") == "1" else ["--disable-gpu"]
        chromium = runner.chromium.launch(**options)
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    tab = context.new_page()
    tab.set_default_timeout(8000)
    yield tab
    context.close()


@pytest.fixture
def staff_url(qa_app):
    app, _ = qa_app
    server = make_server("127.0.0.1", 0, app, threaded=True)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        worker.join()
        server.server_close()


def sign_in(page, base, username, password=PASSWORD):
    page.goto(base + "/backoffice/login")
    page.locator('input[name="username"]').fill(username)
    page.locator('input[name="password"]').fill(password)
    with page.expect_response(lambda r: r.url.endswith("/api/auth/login")) as pending:
        page.get_by_role("button", name="Sign in", exact=True).click()
    return pending.value.status


def open_admin(page, base):
    assert sign_in(page, base, "qa-admin") == 200
    page.get_by_role("link", name="Manage employees").click()
    expect(page.get_by_role("heading", name="User management")).to_be_visible()
    expect(page.locator("#employees")).to_contain_text("qa-employee")


def open_stock(page, base):
    assert sign_in(page, base, "qa-employee") == 200
    page.get_by_role("link", name="Open branch inventory").click()
    expect(page.locator("#branch")).to_have_text("Hasa")
    expect(page.locator("#items")).to_contain_text(LAPTOP)


def employee_row(page, user):
    return page.locator("#employees tr").filter(has_text=user)


def disable_employee(page, base):
    open_admin(page, base)
    employee_row(page, "qa-employee").get_by_role("button", name="Deactivate qa-employee", exact=True).click()
    page.get_by_role("button", name="Deactivate account").click()
    expect(employee_row(page, "qa-employee")).to_have_count(0)


def laptop_row(page):
    return page.locator("#items tr").filter(has_text=LAPTOP)


def adjust(page, action, amount, expected_status):
    laptop_row(page).get_by_role("button", name=re.compile(action, re.I)).click()
    page.locator('dialog input[name="quantity"]').fill(str(amount))
    with page.expect_response(lambda r: r.url.endswith(f"/{LAPTOP}/{action}")) as pending:
        page.get_by_role("button", name="Save", exact=True).click()
    assert pending.value.status == expected_status


def test_01_admin_sign_in_and_wrong_password(page, staff_url):
    assert sign_in(page, staff_url, "qa-admin", "not-the-fixture-password") == 401
    expect(page.locator("#login-error")).to_be_visible()
    assert sign_in(page, staff_url, "qa-admin") == 200
    expect(page.get_by_role("link", name="Manage employees")).to_be_visible()


def test_02_admin_lists_employees_without_passwords(page, staff_url):
    open_admin(page, staff_url)
    expect(employee_row(page, "qa-other")).to_contain_text("Damam")
    assert PASSWORD not in page.locator("body").inner_text()


def test_03_admin_creates_employee_in_branch(page, staff_url):
    open_admin(page, staff_url)
    page.get_by_role("button", name=re.compile("Create employee")).click()
    dialog = page.get_by_role("dialog")
    dialog.locator('[name="username"]').fill("qa-new")
    dialog.locator('[name="branch"]').select_option(label="Hasa")
    dialog.locator('[name="password"]').fill(PASSWORD)
    dialog.get_by_role("button", name="Create employee", exact=True).click()
    expect(employee_row(page, "qa-new")).to_contain_text("Hasa")


def test_04_admin_changes_employee_branch(page, staff_url):
    open_admin(page, staff_url)
    employee_row(page, "qa-employee").get_by_role("button", name="Edit user").click()
    page.get_by_role("dialog").locator('[name="branch"]').select_option(label="Damam")
    page.get_by_role("button", name="Save changes").click()
    expect(employee_row(page, "qa-employee")).to_contain_text("Damam")


def test_05_admin_disables_employee_without_deleting_stock(page, staff_url, qa_app):
    disable_employee(page, staff_url)
    assert stock_quantity(qa_app[1], 1) == 10


def test_06_disabled_employee_cannot_sign_in(page, staff_url, browser):
    assert sign_in(page, staff_url, "qa-employee") == 200
    expect(page.get_by_role("link", name="Open branch inventory")).to_be_visible()
    with browser.new_context() as admin:
        disable_employee(admin.new_page(), staff_url)
    with browser.new_context() as attempted_login:
        employee = attempted_login.new_page()
        assert sign_in(employee, staff_url, "qa-employee") == 401
        expect(employee.locator("#login-error")).to_be_visible()


def test_07_employee_adds_stock(page, staff_url, qa_app):
    open_stock(page, staff_url)
    adjust(page, "add", 3, 200)
    expect(laptop_row(page).get_by_role("cell", name="13", exact=True)).to_be_visible()
    assert (stock_quantity(qa_app[1], 1), stock_quantity(qa_app[1], 2)) == (13, 4)


def test_08_employee_removes_stock_but_not_more_than_available(page, staff_url, qa_app):
    open_stock(page, staff_url)
    adjust(page, "remove", 2, 200)
    expect(laptop_row(page).get_by_role("cell", name="8", exact=True)).to_be_visible()
    adjust(page, "remove", 9, 409)
    expect(page.locator("#adjust-error")).to_contain_text("not enough stock")
    assert stock_quantity(qa_app[1], 1) == 8


def test_09_employee_sees_only_assigned_inventory(page, staff_url):
    open_stock(page, staff_url)
    expect(page.locator("#items")).not_to_contain_text(CABLE)
    expect(laptop_row(page).get_by_role("cell", name="10", exact=True)).to_be_visible()


@pytest.fixture
def visitor_url():
    address = os.getenv("HBNTORY_QA_VISITOR_URL")
    if not address:
        pytest.skip("Needs the local isolated FE-04 + BE-07 visitor stack")
    host = urlparse(address)
    if host.scheme != "http" or host.hostname not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Use the local isolated QA visitor stack, not a deployment")
    return address


def ask(page, base, question):
    page.goto(base)
    page.locator("#question").fill(question)
    with page.expect_response(lambda r: r.url.endswith("/api/ask"), timeout=180000) as pending:
        page.locator("#submit-question").click()
    assert pending.value.status == 200
    assert "cookie" not in pending.value.request.all_headers()
    expect(page.locator("#answer")).to_be_visible()
    return page.locator("#answer-text").inner_text()


def test_10_visitor_product_details_and_unknown_sku(page, visitor_url):
    details = ask(page, visitor_url, f"Give product details for {LAPTOP}.")
    assert re.search(r"laptop|HB-LAP-1001", details, re.I)
    unknown = ask(page, visitor_url, "Give product details for HB-FAKE-0000.")
    assert re.search(r"not found|could not find|does not exist|not in the catalog", unknown, re.I)


def test_11_visitor_reads_seeded_branch_quantities(page, visitor_url):
    answer = ask(page, visitor_url, f"How many {LAPTOP} are in Hasa and Damam? Give each quantity.")
    assert re.search(r"Hasa[^.\n]{0,45}\b10\b|\b10\b[^.\n]{0,25}Hasa", answer, re.I)
    assert re.search(r"Damam[^.\n]{0,45}\b4\b|\b4\b[^.\n]{0,25}Damam", answer, re.I)


def test_12_visitor_asks_about_branch_and_unknown_branch(page, visitor_url):
    answer = ask(page, visitor_url, "What products are in stock in the Hasa branch?")
    assert re.search(r"HB-LAP-1001|laptop", answer, re.I)
    unknown = ask(page, visitor_url, "What products are in stock at the NoSuchBranchFixture branch?")
    assert re.search(r"not found|could not find|does not exist|no branch", unknown, re.I)


def test_13_visitor_shopping_list_and_shortage(page, visitor_url):
    fits = ask(page, visitor_url, f"I need 2 {LAPTOP} and 1 {CABLE}. Which single branch can fill this list?")
    assert re.search(r"Damam", fits, re.I)
    shortage = ask(page, visitor_url, f"I need 999 {LAPTOP} in one branch. Can any branch fill it? Explain what is missing.")
    assert re.search(r"no branch|not enough|cannot|can't|insufficient|short|missing", shortage, re.I)
