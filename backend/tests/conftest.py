"""Shared fixtures. Each test gets its own file-based SQLite database."""

import pytest


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """bcrypt is deliberately slow; use its cheapest setting so the suite stays quick."""
    from app.core import security

    monkeypatch.setattr(security, "BCRYPT_ROUNDS", 4)


@pytest.fixture
def clean_caches():
    """get_settings and get_engine are cached; reset them around tests that change the env."""
    from app.core.config import get_settings
    from app.db.session import get_engine

    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def jwt_secret():
    return "test-secret-that-is-at-least-32-bytes"


@pytest.fixture
def engine(tmp_path):
    # Imports live inside the fixture so tests that do not need the database
    # (like the health check) never depend on it.
    from app.db.init_db import init_db
    from app.db.session import create_db_engine

    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    init_db(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine):
    from sqlalchemy.orm import Session

    with Session(engine) as session:
        yield session


@pytest.fixture
def client(engine, monkeypatch, clean_caches, jwt_secret):
    """A test client whose get_db dependency points at this test's own database."""
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

    from app.db.session import get_db
    from app.main import create_app

    monkeypatch.setenv("JWT_SECRET", jwt_secret)
    monkeypatch.delenv("ACCESS_TOKEN_EXPIRE_MINUTES", raising=False)
    app = create_app()

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)
