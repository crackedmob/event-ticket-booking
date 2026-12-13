"""POST /api/auth/login"""

import jwt
import pytest

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
USER = {"name": "Asha Rao", "email": "asha@example.com", "password": "password123"}
CREDENTIALS = {"email": USER["email"], "password": USER["password"]}


@pytest.fixture
def registered_user(client):
    return client.post(REGISTER_URL, json=USER).json()


def test_login_returns_a_bearer_token_for_the_user(client, registered_user, jwt_secret):
    response = client.post(LOGIN_URL, json=CREDENTIALS)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    claims = jwt.decode(body["access_token"], jwt_secret, algorithms=["HS256"])
    assert claims["sub"] == str(registered_user["id"])


def test_token_lifetime_follows_the_setting(client, registered_user, jwt_secret):
    token = client.post(LOGIN_URL, json=CREDENTIALS).json()["access_token"]

    claims = jwt.decode(token, jwt_secret, algorithms=["HS256"])

    assert claims["exp"] - claims["iat"] == 60 * 60


def test_login_ignores_email_case(client, registered_user):
    response = client.post(LOGIN_URL, json={**CREDENTIALS, "email": "ASHA@Example.com"})

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        (USER["email"], "wrong-password"),
        ("nobody@example.com", USER["password"]),
    ],
)
def test_bad_credentials_get_the_same_401(client, registered_user, email, password):
    response = client.post(LOGIN_URL, json={"email": email, "password": password})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}


def test_login_requires_email_and_password(client):
    assert client.post(LOGIN_URL, json={}).status_code == 422
