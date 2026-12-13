"""The create-admin command-line tool."""

import pytest
from app.cli import main
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.models.user import User, UserRole

ARGS = [
    "create-admin",
    "--name",
    "Site Admin",
    "--email",
    "admin@example.com",
    "--password",
    "password123",
]


@pytest.fixture
def database(monkeypatch, tmp_path, clean_caches):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'cli.db'}")
    monkeypatch.setenv("JWT_SECRET", "s3cret")
    yield
    get_engine().dispose()


def stored_users() -> list[User]:
    with Session(get_engine()) as db:
        return list(db.scalars(select(User)))


def test_create_admin_stores_an_admin_user(database, capsys):
    assert main(ARGS) == 0

    [user] = stored_users()
    assert user.email == "admin@example.com"
    assert user.role is UserRole.ADMIN
    assert "admin@example.com" in capsys.readouterr().out


def test_password_is_prompted_for_when_not_given(database, monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda prompt="": "password123")

    assert main(ARGS[:-2]) == 0
    assert len(stored_users()) == 1


def test_duplicate_email_fails_with_a_message(database, capsys):
    assert main(ARGS) == 0

    assert main(ARGS) == 1
    assert "already registered" in capsys.readouterr().err


def test_invalid_input_fails_with_a_message(database, capsys):
    assert main([*ARGS[:-1], "short"]) == 1

    assert "password" in capsys.readouterr().err.lower()
