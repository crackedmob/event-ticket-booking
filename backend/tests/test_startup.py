"""On startup the app creates any missing tables (no migration tool is used)."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.db.session import get_engine
from app.main import create_app


def test_startup_creates_missing_tables(monkeypatch, tmp_path, clean_caches):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'startup.db'}")
    monkeypatch.setenv("JWT_SECRET", "s3cret")

    with TestClient(create_app()):
        assert inspect(get_engine()).has_table("users")

    get_engine().dispose()
