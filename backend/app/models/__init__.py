"""ORM models. Importing this package registers every table on Base."""

from app.models.user import User, UserRole

__all__ = ["User", "UserRole"]
