"""get_current_user, require_admin and GET /api/auth/me."""

from datetime import timedelta

import pytest
from fastapi import Depends

from app.api.deps import require_admin
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.services.auth_service import register_user

ME_URL = "/api/auth/me"
ADMIN_ONLY_URL = "/_admin-only"


def make_user(db_session, email: str, role: UserRole = UserRole.USER) -> User:
    data = UserCreate(name="Test User", email=email, password="password123")
    return register_user(db_session, data, role=role)


def bearer(subject, secret: str, expires_in: timedelta = timedelta(minutes=5)) -> dict:
    token = create_access_token(str(subject), secret, expires_in)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_only_route(client):
    """A throwaway route that exists only to exercise the require_admin dependency."""
    client.app.add_api_route(
        ADMIN_ONLY_URL, lambda: {"ok": True}, dependencies=[Depends(require_admin)]
    )


def test_me_returns_the_logged_in_user(client, db_session, jwt_secret):
    user = make_user(db_session, "asha@example.com")

    response = client.get(ME_URL, headers=bearer(user.id, jwt_secret))

    assert response.status_code == 200
    assert response.json()["email"] == "asha@example.com"
    assert response.json()["role"] == "user"


def test_missing_token_is_unauthorized(client):
    response = client.get(ME_URL)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "authorization", ["Bearer not-a-token", "Basic YXNoYTpwYXNzd29yZA==", "Bearer"]
)
def test_malformed_credentials_are_unauthorized(client, authorization):
    response = client.get(ME_URL, headers={"Authorization": authorization})

    assert response.status_code == 401


def test_expired_token_is_unauthorized(client, db_session, jwt_secret):
    user = make_user(db_session, "asha@example.com")

    response = client.get(ME_URL, headers=bearer(user.id, jwt_secret, timedelta(minutes=-1)))

    assert response.status_code == 401


def test_token_signed_with_another_secret_is_unauthorized(client, db_session):
    user = make_user(db_session, "asha@example.com")

    response = client.get(
        ME_URL, headers=bearer(user.id, "some-other-secret-that-is-at-least-32-bytes")
    )

    assert response.status_code == 401


def test_token_for_a_user_that_does_not_exist_is_unauthorized(client, jwt_secret):
    response = client.get(ME_URL, headers=bearer(9999, jwt_secret))

    assert response.status_code == 401


def test_token_with_a_non_numeric_subject_is_unauthorized(client, jwt_secret):
    response = client.get(ME_URL, headers=bearer("abc", jwt_secret))

    assert response.status_code == 401


def test_admin_route_allows_an_admin(client, db_session, jwt_secret, admin_only_route):
    admin = make_user(db_session, "admin@example.com", UserRole.ADMIN)

    response = client.get(ADMIN_ONLY_URL, headers=bearer(admin.id, jwt_secret))

    assert response.status_code == 200


def test_admin_route_forbids_a_regular_user(client, db_session, jwt_secret, admin_only_route):
    user = make_user(db_session, "asha@example.com")

    response = client.get(ADMIN_ONLY_URL, headers=bearer(user.id, jwt_secret))

    assert response.status_code == 403
    assert response.json() == {"detail": "Admin access required"}


def test_admin_route_without_a_token_is_unauthorized(client, admin_only_route):
    assert client.get(ADMIN_ONLY_URL).status_code == 401
