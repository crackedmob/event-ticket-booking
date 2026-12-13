"""Registration and login rules."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories import user_repository
from app.schemas.user import UserCreate


class EmailAlreadyRegisteredError(Exception):
    """Another account already uses this email address."""


class InvalidCredentialsError(Exception):
    """The email or password is wrong. Deliberately does not say which."""


def register_user(db: Session, data: UserCreate, role: UserRole = UserRole.USER) -> User:
    """Create an account. Only trusted code (like the admin CLI) passes a non-default role."""
    if user_repository.get_by_email(db, data.email) is not None:
        raise EmailAlreadyRegisteredError(data.email)

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=role,
    )
    try:
        return user_repository.add(db, user)
    except IntegrityError:
        # Two requests registered the same email at the same moment.
        db.rollback()
        raise EmailAlreadyRegisteredError(data.email) from None


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user for valid credentials, otherwise raise InvalidCredentialsError."""
    user = user_repository.get_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    return user
