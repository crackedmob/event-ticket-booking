"""Event rules."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event
from app.repositories import booking_repository, event_repository
from app.schemas.event import EventCreate, EventSearchParams


class EventCodeAlreadyExistsError(Exception):
    """Another event already uses this event code."""


class EventNotFoundError(Exception):
    """There is no event with this id."""


class EventHasBookingsError(Exception):
    """Events that have bookings are kept so booking history stays intact."""


def _get_event(db: Session, event_id: int) -> Event:
    event = event_repository.get_by_id(db, event_id)
    if event is None:
        raise EventNotFoundError(event_id)
    return event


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


def update_event(db: Session, event_id: int, data: EventCreate) -> Event:
    """Replace every detail of an event. Keeping its own code is fine; taking another's is not."""
    event = _get_event(db, event_id)
    other = event_repository.get_by_code(db, data.event_code)
    if other is not None and other.id != event.id:
        raise EventCodeAlreadyExistsError(data.event_code)

    for field, value in data.model_dump().items():
        setattr(event, field, value)
    try:
        return event_repository.save(db, event)
    except IntegrityError:
        db.rollback()
        raise EventCodeAlreadyExistsError(data.event_code) from None


def delete_event(db: Session, event_id: int) -> None:
    event = _get_event(db, event_id)
    if booking_repository.exists_for_event(db, event_id):
        raise EventHasBookingsError(event_id)
    event_repository.delete(db, event)


def add_seats(db: Session, event_id: int, seats: int) -> Event:
    event = event_repository.add_seats(db, event_id, seats)
    if event is None:
        raise EventNotFoundError(event_id)
    return event


def search_events(db: Session, params: EventSearchParams) -> list[Event]:
    """Upcoming events matching the filters; with no filters, every upcoming event."""
    return event_repository.search_upcoming(db, now=datetime.now(UTC), **params.model_dump())
