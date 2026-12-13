"""Create the database tables."""

from sqlalchemy import Engine

from app.db.base import Base


def init_db(engine: Engine) -> None:
    """Create any missing tables.

    Importing app.models first registers every model on Base, so none is forgotten.
    """
    import app.models  # noqa: F401

    Base.metadata.create_all(engine)
