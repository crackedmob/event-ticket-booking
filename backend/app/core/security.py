"""Password hashing (bcrypt) and JSON Web Tokens (PyJWT)."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

ALGORITHM = "HS256"
# bcrypt silently ignores bytes beyond 72, so longer passwords are refused instead.
MAX_PASSWORD_BYTES = 72
# Work factor for bcrypt. Tests lower it so the suite stays fast.
BCRYPT_ROUNDS = 12


class InvalidTokenError(Exception):
    """The token is malformed, expired, unsigned, or signed with the wrong key."""


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash of the password."""
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes long")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against a stored hash; anything unusable simply fails."""
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash.encode("ascii"))
    except ValueError:
        return False


def create_access_token(subject: str, secret: str, expires_in: timedelta) -> str:
    """Sign a token that names the subject and expires after `expires_in`."""
    now = datetime.now(UTC)
    claims = {"sub": subject, "iat": now, "exp": now + expires_in}
    return jwt.encode(claims, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, secret: str) -> str:
    """Return the subject of a valid token, or raise InvalidTokenError."""
    try:
        claims = jwt.decode(
            token, secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]}
        )
    except jwt.PyJWTError as error:
        raise InvalidTokenError(str(error)) from error
    return claims["sub"]
