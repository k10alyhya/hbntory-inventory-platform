"""Check that the staff login page loads its own static files."""
import unittest

from app import create_app
from app.config import TestingConfig


class LoginPageTest(unittest.TestCase):
    """Cover the Flask sign-in page and its assets."""

    def setUp(self):
        """Create a test client for the Flask app."""
        app = create_app(TestingConfig)
        self.client = app.test_client()

    def test_login_page_loads_only_real_client_assets(self):
        """Verify that the page uses its assets rather than the demo files."""
        page = self.client.get("/backoffice/login")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertNotIn("auth-preview.js", html)
        for name in ("login.css", "auth-api.js", "login.js"):
            path = f"/static/backoffice/{name}"
            self.assertIn(path, html)
            with self.client.get(path) as asset:
                self.assertEqual(asset.status_code, 200)
        icon_path = "/static/backoffice/assets/login-toggle-icon.svg"
        with self.client.get(icon_path) as icon:
            self.assertEqual(icon.status_code, 200)


if __name__ == "__main__":
    unittest.main()
