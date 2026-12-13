"""Shared fixtures. Each test gets its own file-based SQLite database."""

import pytest


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """bcrypt is deliberately slow; use its cheapest setting so the suite stays quick."""
    from app.core import security

    monkeypatch.setattr(security, "BCRYPT_ROUNDS", 4)


@pytest.fixture
def engine(tmp_path):
    # Imports live inside the fixture so tests that do not need the database
    # (like the health check) never depend on it.
    import app.models  # noqa: F401  (registers every table on Base)
    from app.db.base import Base
    from app.db.session import create_db_engine

    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine):
    from sqlalchemy.orm import Session

    with Session(engine) as session:
        yield session
