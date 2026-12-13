"""POST /api/auth/register"""

import pytest
from sqlalchemy import select

from app.core.security import verify_password
from app.models.user import User
from app.schemas.user import UserCreate
from app.services import auth_service

URL = "/api/auth/register"
VALID = {"name": "Asha Rao", "email": "asha@example.com", "password": "password123"}


def test_register_creates_a_user_and_hides_the_password(client):
    response = client.post(URL, json=VALID)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "Asha Rao"
    assert body["email"] == "asha@example.com"
    assert body["role"] == "user"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_stores_a_hashed_password(client, db_session):
    client.post(URL, json=VALID)

    user = db_session.scalars(select(User)).one()
    assert user.password_hash != VALID["password"]
    assert verify_password(VALID["password"], user.password_hash)


def test_email_is_stored_in_lowercase(client):
    response = client.post(URL, json={**VALID, "email": "Asha@Example.COM"})

    assert response.json()["email"] == "asha@example.com"


def test_duplicate_email_is_rejected_ignoring_case(client):
    client.post(URL, json=VALID)

    response = client.post(URL, json={**VALID, "email": "ASHA@example.com"})

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already registered"}


def test_register_cannot_create_an_admin(client):
    response = client.post(URL, json={**VALID, "role": "admin"})

    assert response.status_code == 201
    assert response.json()["role"] == "user"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("password", "short"),
        ("password", "x" * 73),
        ("password", "é" * 37),  # 74 bytes in UTF-8
        ("name", ""),
        ("name", "   "),
    ],
)
def test_invalid_input_is_rejected(client, field, value):
    response = client.post(URL, json={**VALID, field: value})

    assert response.status_code == 422


def test_missing_fields_are_rejected(client):
    assert client.post(URL, json={}).status_code == 422


def test_a_duplicate_caught_by_the_database_is_reported_as_a_duplicate(db_session, monkeypatch):
    data = UserCreate(name="Asha Rao", email="asha@example.com", password="password123")
    auth_service.register_user(db_session, data)
    # Simulate two requests racing: the pre-check misses, the unique constraint catches it.
    monkeypatch.setattr(auth_service.user_repository, "get_by_email", lambda *_: None)

    with pytest.raises(auth_service.EmailAlreadyRegisteredError):
        auth_service.register_user(db_session, data)
