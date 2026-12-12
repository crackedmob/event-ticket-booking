"""Password hashing and JSON Web Token helpers."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "unit-test-secret-that-is-at-least-32-bytes"


def test_hash_is_not_the_plain_password():
    assert hash_password("correct horse") != "correct horse"


def test_correct_password_verifies():
    assert verify_password("correct horse", hash_password("correct horse"))


def test_wrong_password_does_not_verify():
    assert not verify_password("wrong", hash_password("correct horse"))


def test_same_password_gets_a_different_hash_each_time():
    assert hash_password("same") != hash_password("same")


def test_password_longer_than_72_bytes_is_rejected():
    with pytest.raises(ValueError):
        hash_password("x" * 73)


def test_password_longer_than_72_bytes_never_verifies():
    assert not verify_password("x" * 73, hash_password("x" * 72))


def test_malformed_hash_never_verifies():
    assert not verify_password("anything", "not-a-bcrypt-hash")


def test_token_round_trip_returns_the_subject():
    token = create_access_token("42", SECRET, expires_in=timedelta(minutes=5))

    assert decode_access_token(token, SECRET) == "42"


def test_expired_token_is_rejected():
    token = create_access_token("42", SECRET, expires_in=timedelta(minutes=-1))

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)


def test_token_signed_with_another_secret_is_rejected():
    token = create_access_token(
        "42", "some-other-secret-that-is-at-least-32-bytes", expires_in=timedelta(minutes=5)
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)


def test_garbage_is_rejected():
    with pytest.raises(InvalidTokenError):
        decode_access_token("not-a-token", SECRET)


def test_unsigned_token_is_rejected():
    token = jwt.encode(
        {"sub": "42", "exp": datetime.now(UTC) + timedelta(minutes=5)}, key=None, algorithm="none"
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)


def test_token_without_a_subject_is_rejected():
    token = jwt.encode({"exp": datetime.now(UTC) + timedelta(minutes=5)}, SECRET, algorithm="HS256")

    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)
