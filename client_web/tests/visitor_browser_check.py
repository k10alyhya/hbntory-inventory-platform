"""Browser test with a local HTTP fixture, not the real BE-07 service."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Event, Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

WEB = Path(__file__).resolve().parents[1]
TARGET = Path(os.environ.get("FE04_EVIDENCE", "/tmp/hbntory-fe04-evidence"))
REQUESTS = []
slow_received = Event()
release_slow = Event()


class Fixture(SimpleHTTPRequestHandler):
    """Serve the visitor page and fixed sample responses over HTTP."""

    def log_message(self, *_):
        """Keep browser test output short."""

    def do_POST(self):
        """Record the request and return a sample response for the scenario."""
        if urlsplit(self.path).path != "/api/ask":
            self.send_error(404)
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        REQUESTS.append((body, self.headers.get("Cookie"),
                         self.headers.get("Authorization")))
        question = body["question"]
        replies = {
            "unavailable": (503, {"error": "ai_unavailable"}),
            "empty": (200, {"answer": ""}),
            "invalid": (400, {"error": "invalid_question"}),
            "no match": (200, {"answer": "No matching product was found."}),
            "catalog down": (200, {"answer": "Catalog details are unavailable."}),
            "literal": (200, {"answer": "<b>Literal sample text</b>"}),
        }
        if question == "hold":
            slow_received.set()
            release_slow.wait(20)
            code, payload = 200, {"answer": "First response"}
        else:
            code, payload = replies.get(question, (200, {
                "answer": "Sample: Hasa has 4 USB barcode scanners.",
                "tools_used": ["not displayed"],
            }))
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The browser intentionally aborts the old request.


def run():
    """Check the public form, request isolation, responses and refresh."""
    TARGET.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(
        Fixture, directory=str(WEB)
    ))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            chrome = os.environ.get("CHROMIUM")
            browser = p.chromium.launch(
                executable_path=chrome, args=["--no-sandbox", "--disable-gpu"]
            )
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            ctx.add_cookies([{"name": "fixture-cookie", "value": "test",
                              "url": url}])
            page = ctx.new_page()
            page.add_init_script("""document.addEventListener('DOMContentLoaded', () => {
              const label = document.createElement('p');
              label.className = 'pill';
              label.textContent = 'Preview · sample responses only';
              document.querySelector('.lookup').prepend(label);
            });""")
            page.clock.install()
            page.goto(url)
            box = page.get_by_role("textbox")
            status = page.get_by_role("status")
            answer = page.locator("#answer-text")
            submit = page.get_by_role("button", name="Check stock")
            examples = page.locator("[data-question]").all()

            def ask(question):
                box.fill(question)
                submit.click()

            ask("   ")
            expect(status).to_contain_text("1 to 500")
            assert not REQUESTS
            ask("hold")
            expect(status).to_have_text("Checking stock…")
            assert slow_received.wait(2)
            expect(submit).to_be_disabled()
            for example in examples:
                expect(example).to_be_disabled()
            box.press("Enter")
            page.locator("#lookup-form").evaluate("(form) => form.requestSubmit()")
            page.clock.fast_forward(10001)
            expect(status).to_have_text(
                "Still checking. The first answer can take a couple of minutes."
            )
            assert [body["question"] for body, _, _ in REQUESTS] == ["hold"]
            page.screenshot(path=TARGET / "FE-04-01-pending.png")
            release_slow.set()
            expect(answer).to_have_text("First response")
            expect(submit).to_be_enabled()
            for example in examples:
                expect(example).to_be_enabled()
            page.get_by_role("button", name="Tell me about a product").click()
            expect(answer).to_contain_text("Hasa has 4")
            assert REQUESTS[-1][0] == {"question": "Tell me about HB-LAP-1001"}

            ask("no match")
            expect(answer).to_have_text("No matching product was found.")
            ask("catalog down")
            expect(answer).to_have_text("Catalog details are unavailable.")
            ask("literal")
            expect(answer).to_have_text("<b>Literal sample text</b>")
            assert answer.locator("b").count() == 0
            for question, message in [
                ("invalid", "1 to 500"),
                ("empty", "No answer received"),
                ("unavailable", "temporarily unavailable"),
            ]:
                ask(question)
                expect(status).to_contain_text(message)
                expect(page.locator("#answer")).to_be_hidden()
                expect(submit).to_be_enabled()
            page.screenshot(path=TARGET / "FE-04-02-unavailable.png")
            assert all(set(b) == {"question"} and not c and not a
                       for b, c, a in REQUESTS)
            page.reload()
            expect(page.locator("#answer")).to_be_hidden()
            expect(answer).to_have_text("")
            assert set(page.evaluate("Object.keys(localStorage)")) <= {
                "hbntory.theme"
            }
            browser.close()
    finally:
        release_slow.set()
        server.shutdown()
        server.server_close()
    print("PASS: visitor flow, HTTP fixtures, no credentials/history, "
          "input, single in-flight request, slow hint, safe text, and API responses.")


if __name__ == "__main__":
    run()
