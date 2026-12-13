"""Event rules."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event
from app.repositories import event_repository
from app.schemas.event import EventCreate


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
