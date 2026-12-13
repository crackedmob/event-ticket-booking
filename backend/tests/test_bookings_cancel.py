"""POST /api/bookings/{id}/cancel"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus
from app.models.event import Event


def url(booking_id: int) -> str:
    return f"/api/bookings/{booking_id}/cancel"


def test_a_user_can_cancel_their_booking(
    client, make_event, make_user, make_booking, headers_for, db_session
):
    asha = make_user("asha@example.com")
    event = make_event(seats_available=10)
    booking = make_booking(asha, event, tickets=3)

    response = client.post(url(booking.id), headers=headers_for(asha))

    assert response.status_code == 200
    assert response.json()["id"] == booking.id
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None
    db_session.refresh(booking)
    assert booking.status is BookingStatus.CANCELLED
    assert abs(booking.cancelled_at - datetime.now(UTC)) < timedelta(minutes=1)


def test_cancelling_gives_the_seats_back(
    client, make_event, make_user, make_booking, headers_for, db_session
):
    asha = make_user("asha@example.com")
    event = make_event(seats_available=10)
    booking = make_booking(asha, event, tickets=3)

    client.post(url(booking.id), headers=headers_for(asha))

    db_session.refresh(event)
    assert event.seats_available == 13


def test_a_cancelled_booking_cannot_be_cancelled_again(
    client, make_event, make_user, make_booking, headers_for, db_session
):
    asha = make_user("asha@example.com")
    event = make_event(seats_available=10)
    booking = make_booking(asha, event, tickets=3)
    client.post(url(booking.id), headers=headers_for(asha))

    response = client.post(url(booking.id), headers=headers_for(asha))

    assert response.status_code == 409
    assert response.json() == {"detail": "Booking is already cancelled"}
    db_session.refresh(event)
    assert event.seats_available == 13


def test_a_booking_for_an_event_that_has_started_cannot_be_cancelled(
    client, make_event, make_user, make_booking, headers_for, db_session
):
    asha = make_user("asha@example.com")
    event = make_event(starts_at=datetime.now(UTC) - timedelta(minutes=1), seats_available=10)
    booking = make_booking(asha, event, tickets=2)

    response = client.post(url(booking.id), headers=headers_for(asha))

    assert response.status_code == 409
    assert response.json() == {"detail": "Event has already started"}
    db_session.refresh(booking)
    db_session.refresh(event)
    assert booking.status is BookingStatus.CONFIRMED
    assert event.seats_available == 10


def test_someone_elses_booking_cannot_be_cancelled(
    client, make_event, make_user, make_booking, headers_for, db_session
):
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")
    event = make_event(seats_available=10)
    booking = make_booking(asha, event)

    response = client.post(url(booking.id), headers=headers_for(ravi))

    assert response.status_code == 403
    assert response.json() == {"detail": "You can only cancel your own bookings"}
    db_session.refresh(booking)
    assert booking.status is BookingStatus.CONFIRMED


def test_even_an_admin_cannot_cancel_someone_elses_booking(
    client, make_event, make_user, make_booking, admin_headers
):
    asha = make_user("asha@example.com")
    booking = make_booking(asha, make_event())

    assert client.post(url(booking.id), headers=admin_headers).status_code == 403


def test_cancelling_an_unknown_booking_is_404(client, user_headers):
    response = client.post(url(9999), headers=user_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Booking not found"}


def test_cancelling_requires_login(client, make_event, make_user, make_booking):
    booking = make_booking(make_user("asha@example.com"), make_event())

    assert client.post(url(booking.id)).status_code == 401


def test_stale_data_can_never_return_the_seats_twice(engine, make_event, make_user, make_booking):
    """Two sessions both saw a confirmed booking; only the first cancel may return seats."""
    from app.services import booking_service

    asha = make_user("asha@example.com")
    event = make_event(seats_available=10)
    booking = make_booking(asha, event, tickets=4)

    with Session(engine) as one, Session(engine) as two:
        one_user = one.get(type(asha), asha.id)
        two_user = two.get(type(asha), asha.id)
        one.get(Booking, booking.id)
        two.get(Booking, booking.id)

        booking_service.cancel_booking(one, one_user, booking.id)
        with pytest.raises(booking_service.BookingAlreadyCancelledError):
            booking_service.cancel_booking(two, two_user, booking.id)

    with Session(engine) as check:
        assert check.get(Event, event.id).seats_available == 14
