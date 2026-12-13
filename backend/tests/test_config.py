"""Settings come from environment variables so secrets never live in code."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_read_values_from_the_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./custom.db")
    monkeypatch.setenv("JWT_SECRET", "s3cret")

    settings = Settings(_env_file=None)

    assert settings.database_url == "sqlite:///./custom.db"
    assert settings.jwt_secret == "s3cret"


def test_database_url_defaults_to_a_local_sqlite_file(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("JWT_SECRET", "s3cret")

    settings = Settings(_env_file=None)

    assert settings.database_url == "sqlite:///./ticket_booking.db"


def test_jwt_secret_is_required(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_access_token_lifetime_defaults_to_one_hour(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "s3cret")
    monkeypatch.delenv("ACCESS_TOKEN_EXPIRE_MINUTES", raising=False)

    assert Settings(_env_file=None).access_token_expire_minutes == 60


def test_access_token_lifetime_can_be_set_from_the_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "s3cret")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")

    assert Settings(_env_file=None).access_token_expire_minutes == 15
