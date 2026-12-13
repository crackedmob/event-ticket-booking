"""Shared fixtures. Each test gets its own file-based SQLite database."""

import itertools
from datetime import timedelta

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


def _headers_for(db_session, jwt_secret, email, role) -> dict:
    """Create a user with the given role and return an Authorization header for them."""
    from app.core.security import create_access_token
    from app.schemas.user import UserCreate
    from app.services.auth_service import register_user

    data = UserCreate(name="Test User", email=email, password="password123")
    user = register_user(db_session, data, role=role)
    token = create_access_token(str(user.id), jwt_secret, timedelta(minutes=30))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(db_session, jwt_secret) -> dict:
    from app.models.user import UserRole

    return _headers_for(db_session, jwt_secret, "admin@example.com", UserRole.ADMIN)


@pytest.fixture
def user_headers(db_session, jwt_secret) -> dict:
    from app.models.user import UserRole

    return _headers_for(db_session, jwt_secret, "user@example.com", UserRole.USER)


@pytest.fixture
def make_event(db_session):
    """Factory that saves an event straight to the database; override any field you need."""
    from datetime import UTC, datetime
    from decimal import Decimal

    from app.models.event import Event, EventCategory

    numbers = itertools.count(1)

    def _make_event(**overrides):
        number = next(numbers)
        values = {
            "event_code": f"EVT-{number}",
            "name": f"Event {number}",
            "venue": "Main Hall",
            "category": EventCategory.CONCERT,
            "starts_at": datetime.now(UTC) + timedelta(days=7),
            "ticket_price": Decimal("100.00"),
            "seats_available": 50,
        }
        event = Event(**{**values, **overrides})
        db_session.add(event)
        db_session.commit()
        db_session.refresh(event)
        return event

    return _make_event


@pytest.fixture
def make_user(db_session):
    """Factory that registers a user with the given email (and role) and returns it."""
    from app.models.user import UserRole
    from app.schemas.user import UserCreate
    from app.services.auth_service import register_user

    def _make_user(email, role=UserRole.USER):
        data = UserCreate(name="Test User", email=email, password="password123")
        return register_user(db_session, data, role=role)

    return _make_user


@pytest.fixture
def headers_for(jwt_secret):
    """Returns a function that builds the Authorization header for a given user."""
    from app.core.security import create_access_token

    def _headers_for(user) -> dict:
        token = create_access_token(str(user.id), jwt_secret, timedelta(minutes=30))
        return {"Authorization": f"Bearer {token}"}

    return _headers_for


@pytest.fixture
def make_booking(db_session):
    """Factory that saves a booking straight to the database (seats are not touched)."""
    from app.models.booking import Booking

    def _make_booking(user, event, **overrides):
        tickets = overrides.pop("tickets", 1)
        values = {
            "user_id": user.id,
            "event_id": event.id,
            "tickets": tickets,
            "total_price": event.ticket_price * tickets,
        }
        booking = Booking(**{**values, **overrides})
        db_session.add(booking)
        db_session.commit()
        db_session.refresh(booking)
        return booking

    return _make_booking
