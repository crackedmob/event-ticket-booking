"""The Booking table."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from app.models.booking import Booking, BookingStatus
from sqlalchemy.exc import IntegrityError

from app.models.user import User


@pytest.fixture
def user(db_session):
    user = User(name="Asha", email="asha@example.com", password_hash="x")
    db_session.add(user)
    db_session.commit()
    return user


def make_booking(user, event, **overrides):
    values = {
        "user_id": user.id,
        "event_id": event.id,
        "tickets": 2,
        "total_price": Decimal("200.00"),
    }
    return Booking(**{**values, **overrides})


def test_a_booking_can_be_saved_and_read_back(db_session, user, make_event):
    event = make_event()
    db_session.add(make_booking(user, event))
    db_session.commit()
    db_session.expire_all()

    booking = db_session.get(Booking, 1)

    assert booking.user_id == user.id
    assert booking.event_id == event.id
    assert booking.tickets == 2
    assert booking.total_price == Decimal("200.00")
    assert booking.status is BookingStatus.CONFIRMED
    assert booking.cancelled_at is None
    assert abs(booking.booked_at - datetime.now(UTC)) < timedelta(minutes=1)
    assert booking.event.name == event.name


def test_a_booking_must_have_at_least_one_ticket(db_session, user, make_event):
    db_session.add(make_booking(user, make_event(), tickets=0))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_a_booking_must_belong_to_a_real_event(db_session, user):
    db_session.add(Booking(user_id=user.id, event_id=999, tickets=1, total_price=Decimal("1")))

    with pytest.raises(IntegrityError):
        db_session.commit()
