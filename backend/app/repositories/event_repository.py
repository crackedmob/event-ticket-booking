"""Database access for events."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event


def get_by_id(db: Session, event_id: int) -> Event | None:
    return db.get(Event, event_id)


def get_by_code(db: Session, event_code: str) -> Event | None:
    return db.scalar(select(Event).where(Event.event_code == event_code))


def save(db: Session, event: Event) -> Event:
    """Insert or update an event; raises IntegrityError if the event code is taken."""
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
