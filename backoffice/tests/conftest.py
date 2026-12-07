"""Shared pytest fixtures for the Backoffice tests."""
import pytest

from app import create_app
from app.config import TestingConfig


@pytest.fixture
def app():
    """A fresh app built with the testing settings."""
    return create_app(TestingConfig)


@pytest.fixture
def client(app):
    """A test client that sends requests without running the server."""
    return app.test_client()
