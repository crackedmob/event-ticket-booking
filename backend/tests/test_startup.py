"""On startup the app creates any missing tables (no migration tool is used)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.core.config import get_settings
from app.db.session import get_engine
from app.main import create_app


@pytest.fixture
def clean_caches():
    """get_settings and get_engine are cached; reset them around tests that change the env."""
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_startup_creates_missing_tables(monkeypatch, tmp_path, clean_caches):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'startup.db'}")
    monkeypatch.setenv("JWT_SECRET", "s3cret")

    with TestClient(create_app()):
        assert inspect(get_engine()).has_table("users")

    get_engine().dispose()
