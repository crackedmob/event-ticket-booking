"""Database access for events."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.event import Event, EventCategory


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


def delete(db: Session, event: Event) -> None:
    db.delete(event)
    db.commit()


def add_seats(db: Session, event_id: int, seats: int) -> Event | None:
    """Raise seats_available inside the database so concurrent changes are never lost."""
    result = db.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available + seats)
    )
    if result.rowcount == 0:
        db.rollback()
        return None
    db.commit()
    return db.get(Event, event_id, populate_existing=True)


def reserve_seats(db: Session, event_id: int, seats: int) -> bool:
    """Take seats off an event only if enough are left; the check and the change are one
    database statement, so two buyers can never both get the last seat.

    Does not commit. Returns False (and changes nothing) when there are too few seats.
    """
    result = db.execute(
        update(Event)
        .where(Event.id == event_id, Event.seats_available >= seats)
        .values(seats_available=Event.seats_available - seats)
    )
    return result.rowcount == 1


def release_seats(db: Session, event_id: int, seats: int) -> None:
    """Give seats back to an event (inside the database). Does not commit."""
    db.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available + seats)
    )


def _contains(column, text: str):
    """Case-insensitive 'contains' that treats % and _ in the text as ordinary characters."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def search_upcoming(
    db: Session,
    *,
    now: datetime,
    name: str | None = None,
    venue: str | None = None,
    category: EventCategory | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    price_min: Decimal | None = None,
    price_max: Decimal | None = None,
) -> list[Event]:
    """Events that have not started yet and match every filter given, soonest first."""
    query = select(Event).where(Event.starts_at > now)
    if name:
        query = query.where(_contains(Event.name, name))
    if venue:
        query = query.where(_contains(Event.venue, venue))
    if category is not None:
        query = query.where(Event.category == category)
    if date_from is not None:
        query = query.where(Event.starts_at >= date_from)
    if date_to is not None:
        query = query.where(Event.starts_at <= date_to)
    if price_min is not None:
        query = query.where(Event.ticket_price >= price_min)
    if price_max is not None:
        query = query.where(Event.ticket_price <= price_max)
    return list(db.scalars(query.order_by(Event.starts_at, Event.id)))
