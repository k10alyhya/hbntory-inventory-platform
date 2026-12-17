"""Serve FE-04 and proxy only POST /api/ask to the local BE-07 service."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

WEB = Path(__file__).resolve().parent
ASK = "http://127.0.0.1:5002/api/ask"
LOCAL_HTTP = build_opener(ProxyHandler({}))


class VisitorHandler(SimpleHTTPRequestHandler):
    """Keep the browser and API on one origin during local testing."""

    def do_POST(self):
        """Forward the question, not the browser's cookies or headers."""
        if self.path != "/api/ask":
            self.send_error(404)
            return
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or int(size) > 8192:
            self.send_error(400)
            return
        request = Request(ASK, data=self.rfile.read(int(size)),
                          headers={"Content-Type": "application/json"},
                          method="POST")
        try:
            with LOCAL_HTTP.open(request, timeout=185) as response:
                status, body = response.status, response.read()
        except HTTPError as error:
            with error:
                status, body = error.code, error.read()
        except (URLError, TimeoutError):
            status, body = 503, b'{"error":"ai_unavailable"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The visitor may have started a new question.


if __name__ == "__main__":
    handler = partial(VisitorHandler, directory=str(WEB))
    with ThreadingHTTPServer(("127.0.0.1", 8080), handler) as server:
        print("Open http://127.0.0.1:8080", flush=True)
        server.serve_forever()
