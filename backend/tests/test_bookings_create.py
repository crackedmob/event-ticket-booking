"""POST /api/events/{id}/book"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus
from app.models.event import Event


def url(event_id: int) -> str:
    return f"/api/events/{event_id}/book"


def book(client, headers, event_id, tickets):
    return client.post(url(event_id), json={"tickets": tickets}, headers=headers)


def test_a_user_can_book_tickets(client, user_headers, make_event, db_session):
    event = make_event(ticket_price=Decimal("499.50"), seats_available=10)

    response = book(client, user_headers, event.id, 3)

    assert response.status_code == 201
    body = response.json()
    assert body["event_id"] == event.id
    assert body["tickets"] == 3
    assert body["total_price"] == 1498.5
    assert body["status"] == "confirmed"
    assert body["cancelled_at"] is None
    assert body["event"]["name"] == event.name
    booking = db_session.scalars(select(Booking)).one()
    assert booking.total_price == Decimal("1498.50")
    assert booking.status is BookingStatus.CONFIRMED


def test_booking_reduces_the_available_seats(client, user_headers, make_event, db_session):
    event = make_event(seats_available=10)

    book(client, user_headers, event.id, 4)

    db_session.refresh(event)
    assert event.seats_available == 6


def test_the_booking_belongs_to_the_user_who_made_it(
    client, make_event, make_user, headers_for, db_session
):
    event = make_event()
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")

    book(client, headers_for(ravi), event.id, 1)

    booking = db_session.scalars(select(Booking)).one()
    assert booking.user_id == ravi.id
    assert booking.user_id != asha.id


def test_the_last_seats_can_be_booked(client, user_headers, make_event, db_session):
    event = make_event(seats_available=2)

    response = book(client, user_headers, event.id, 2)

    assert response.status_code == 201
    db_session.refresh(event)
    assert event.seats_available == 0


def test_a_free_event_can_be_booked(client, user_headers, make_event):
    event = make_event(ticket_price=Decimal("0"))

    response = book(client, user_headers, event.id, 2)

    assert response.status_code == 201
    assert response.json()["total_price"] == 0


def test_the_price_is_frozen_when_booking(
    client, user_headers, admin_headers, make_event, db_session
):
    event = make_event(ticket_price=Decimal("100.00"))
    book(client, user_headers, event.id, 2)
    new_details = {
        "event_code": event.event_code,
        "name": event.name,
        "venue": event.venue,
        "category": "concert",
        "starts_at": event.starts_at.isoformat(),
        "ticket_price": 999,
        "seats_available": 10,
    }

    response = client.put(f"/api/events/{event.id}", json=new_details, headers=admin_headers)

    assert response.status_code == 200
    assert db_session.scalars(select(Booking)).one().total_price == Decimal("200.00")


def test_asking_for_more_seats_than_are_left_is_a_conflict(
    client, user_headers, make_event, db_session
):
    event = make_event(seats_available=2)

    response = book(client, user_headers, event.id, 3)

    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough seats available"}
    db_session.refresh(event)
    assert event.seats_available == 2
    assert db_session.scalars(select(Booking)).all() == []


def test_a_sold_out_event_cannot_be_booked(client, user_headers, make_event):
    event = make_event(seats_available=0)

    assert book(client, user_headers, event.id, 1).status_code == 409


def test_an_event_that_has_started_cannot_be_booked(client, user_headers, make_event, db_session):
    event = make_event(starts_at=datetime.now(UTC) - timedelta(minutes=1), seats_available=5)

    response = book(client, user_headers, event.id, 1)

    assert response.status_code == 409
    assert response.json() == {"detail": "Event has already started"}
    db_session.refresh(event)
    assert event.seats_available == 5


def test_booking_an_unknown_event_is_404(client, user_headers):
    response = book(client, user_headers, 9999, 1)

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "2", True, None])
def test_the_ticket_count_must_be_a_whole_number_of_at_least_one(
    client, user_headers, make_event, db_session, tickets
):
    event = make_event(seats_available=10)

    response = book(client, user_headers, event.id, tickets)

    assert response.status_code == 422
    db_session.refresh(event)
    assert event.seats_available == 10


def test_the_ticket_count_is_required(client, user_headers, make_event):
    event = make_event()

    assert client.post(url(event.id), json={}, headers=user_headers).status_code == 422


def test_booking_requires_login(client, make_event):
    event = make_event()

    assert client.post(url(event.id), json={"tickets": 1}).status_code == 401


def test_stale_data_can_never_oversell_the_last_seat(engine, make_event, make_user):
    """Two sessions both saw one free seat; only the first booking may succeed."""
    from app.services import booking_service

    event = make_event(seats_available=1)
    first = make_user("first@example.com")
    second = make_user("second@example.com")

    with Session(engine) as one, Session(engine) as two:
        one_user = one.get(type(first), first.id)
        two_user = two.get(type(second), second.id)
        one.get(Event, event.id)  # both sessions have now seen "1 seat left"
        two.get(Event, event.id)

        booking_service.book_tickets(one, one_user, event.id, 1)
        with pytest.raises(booking_service.NotEnoughSeatsError):
            booking_service.book_tickets(two, two_user, event.id, 1)

    with Session(engine) as check:
        assert check.get(Event, event.id).seats_available == 0
        assert len(check.scalars(select(Booking)).all()) == 1
