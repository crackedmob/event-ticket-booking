"""Event rules."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event
from app.repositories import event_repository
from app.schemas.event import EventCreate, EventSearchParams


class EventCodeAlreadyExistsError(Exception):
    """Another event already uses this event code."""


def create_event(db: Session, data: EventCreate) -> Event:
    if event_repository.get_by_code(db, data.event_code) is not None:
        raise EventCodeAlreadyExistsError(data.event_code)

    event = Event(**data.model_dump())
    try:
        return event_repository.save(db, event)
    except IntegrityError:
        # Two requests used the same code at the same moment.
        db.rollback()
        raise EventCodeAlreadyExistsError(data.event_code) from None


def search_events(db: Session, params: EventSearchParams) -> list[Event]:
    """Upcoming events matching the filters; with no filters, every upcoming event."""
    return event_repository.search_upcoming(db, now=datetime.now(UTC), **params.model_dump())
