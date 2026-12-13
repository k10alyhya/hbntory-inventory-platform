"""Backoffice configuration, loaded from environment variables (.env)."""
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    """Settings Flask and its extensions read from app.config."""

    # 1. Secrets (from .env, no default on purpose)
    SECRET_KEY = os.environ.get("SECRET_KEY")
    INTERNAL_API_TOKEN = os.environ.get("INTERNAL_API_TOKEN")

    # 2. External services (default for local work)
    PRODUCT_API_URL = os.environ.get(
        "PRODUCT_API_URL", "http://localhost:5001"
    )

    PRODUCT_API_TIMEOUT = 5     # Seconds

    # 3. Session cookie
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # 4. Request size limit (1 MB, then 413)
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024


class TestingConfig(Config):
    """Settings for automated tests."""

    TESTING = True
    SECRET_KEY = "test-secret-key"
    INTERNAL_API_TOKEN = "test-internal-token"
