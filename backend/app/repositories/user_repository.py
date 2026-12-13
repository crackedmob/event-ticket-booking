"""Database access for users."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def add(db: Session, user: User) -> User:
    """Save a new user; raises IntegrityError if the email is already taken."""
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
