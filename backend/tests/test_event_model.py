"""The Event table."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from app.models.event import Event, EventCategory
from sqlalchemy.exc import IntegrityError


def make_event(**overrides) -> Event:
    values = {
        "event_code": "JAZZ-2030",
        "name": "Jazz Night",
        "venue": "Blue Hall",
        "category": EventCategory.CONCERT,
        "starts_at": datetime(2030, 1, 1, 18, 0, tzinfo=UTC),
        "ticket_price": Decimal("499.50"),
        "seats_available": 100,
    }
    return Event(**{**values, **overrides})


def save(db_session, event: Event) -> Event:
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


def test_event_is_saved_and_read_back(db_session):
    event = save(db_session, make_event())

    assert event.id is not None
    assert event.category is EventCategory.CONCERT
    assert event.ticket_price == Decimal("499.50")
    assert event.starts_at == datetime(2030, 1, 1, 18, 0, tzinfo=UTC)
    assert event.starts_at.tzinfo is not None
    assert event.seats_available == 100


def test_event_code_must_be_unique(db_session):
    save(db_session, make_event())

    db_session.add(make_event(name="Another Night"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_seats_available_cannot_be_negative(db_session):
    db_session.add(make_event(seats_available=-1))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_ticket_price_cannot_be_negative(db_session):
    db_session.add(make_event(ticket_price=Decimal("-1.00")))

    with pytest.raises(IntegrityError):
        db_session.commit()
