"""Test fixtures: every test gets a fresh app + isolated temp SQLite DB.

Ye file ready-made hai - tumhe kuch nahi likhna. Jab tum app/ wali files
practice space me likh loge, tab `pytest -v` chalega.
"""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        api_key="",               # auth off for normal tests
        rate_limit_per_minute=0,  # rate limit off so tests never flake
        environment="test",
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture()
def auth_client(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'auth.db'}",
        api_key="test-secret-key",
        rate_limit_per_minute=0,
        environment="test",
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


HIGH_LEAD = {
    "name": "Priya Sharma",
    "email": "Priya.Sharma@Example.com",
    "title": "VP Sales",
    "company": "Acme SaaS",
    "company_size": 120,
    "industry": "SaaS",
    "hiring_signal": True,
}

LOW_LEAD = {
    "name": "Rahul Verma",
    "email": "rahul@example.com",
    "title": "Intern",
    "company": "Local Retail",
    "company_size": 5,
    "industry": "Retail",
    "hiring_signal": False,
}
