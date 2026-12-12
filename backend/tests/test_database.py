"""The database layer: engine, sessions and the get_db dependency."""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import create_db_engine, get_db, get_engine


@pytest.fixture
def clean_caches():
    """get_settings and get_engine are cached; reset them around tests that change the env."""
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_engine_creates_a_file_based_sqlite_database(tmp_path):
    db_file = tmp_path / "app.db"
    engine = create_db_engine(f"sqlite:///{db_file}")

    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar() == 1

    assert db_file.exists()
    engine.dispose()


def test_engine_enforces_foreign_keys(engine):
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_db_session_fixture_uses_its_own_database_file(db_session, tmp_path):
    assert db_session.bind.url.database == str(tmp_path / "test.db")


def test_get_db_yields_a_working_session_and_closes_it(monkeypatch, tmp_path, clean_caches):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'dependency.db'}")
    monkeypatch.setenv("JWT_SECRET", "s3cret")

    dependency = get_db()
    session = next(dependency)

    assert isinstance(session, Session)
    assert session.execute(text("SELECT 1")).scalar() == 1
    assert session.in_transaction()

    dependency.close()

    assert not session.in_transaction()
    get_engine().dispose()
