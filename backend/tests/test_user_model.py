"""The User table."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.user import User, UserRole


def make_user(**overrides) -> User:
    values = {"name": "Asha Rao", "email": "asha@example.com", "password_hash": "hash"}
    return User(**{**values, **overrides})


def test_user_is_saved_with_defaults(db_session):
    user = make_user()
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.role is UserRole.USER
    assert user.created_at.tzinfo is not None
    assert abs(datetime.now(UTC) - user.created_at) < timedelta(seconds=5)


def test_role_can_be_admin(db_session):
    user = make_user(role=UserRole.ADMIN)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.role is UserRole.ADMIN


def test_email_must_be_unique(db_session):
    db_session.add(make_user())
    db_session.commit()

    db_session.add(make_user(name="Someone Else"))
    with pytest.raises(IntegrityError):
        db_session.commit()
