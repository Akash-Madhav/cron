"""Shared pytest fixtures for backend health server tests."""

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def client() -> TestClient:
    settings = Settings(environment="test", docs_enabled=True)
    app = create_app(settings=settings)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def prod_client() -> TestClient:
    settings = Settings(environment="production", docs_enabled=False)
    app = create_app(settings=settings)
    with TestClient(app) as tc:
        yield tc
