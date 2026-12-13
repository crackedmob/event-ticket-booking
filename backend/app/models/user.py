"""The User table."""

import enum
from datetime import UTC, datetime

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime


class UserRole(enum.StrEnum):
    USER = "user"
    ADMIN = "admin"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole, native_enum=False, length=10, values_callable=lambda e: [m.value for m in e]
        ),
        default=UserRole.USER,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utc_now)
