"""An event that has bookings cannot be deleted."""

from sqlalchemy import select

from app.models.booking import Booking, BookingStatus
from app.models.event import Event


def url(event_id: int) -> str:
    return f"/api/events/{event_id}"


def test_an_event_with_a_booking_cannot_be_deleted(
    client, admin_headers, make_event, make_user, make_booking, db_session
):
    event = make_event()
    make_booking(make_user("asha@example.com"), event)

    response = client.delete(url(event.id), headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {"detail": "Event has bookings and cannot be deleted"}
    assert db_session.get(Event, event.id) is not None
    assert len(db_session.scalars(select(Booking)).all()) == 1


def test_cancelled_bookings_still_protect_the_event(
    client, admin_headers, make_event, make_user, make_booking, db_session
):
    event = make_event()
    make_booking(make_user("asha@example.com"), event, status=BookingStatus.CANCELLED)

    assert client.delete(url(event.id), headers=admin_headers).status_code == 409


def test_other_events_bookings_do_not_block_deletion(
    client, admin_headers, make_event, make_user, make_booking, db_session
):
    booked = make_event()
    empty = make_event()
    make_booking(make_user("asha@example.com"), booked)

    response = client.delete(url(empty.id), headers=admin_headers)

    assert response.status_code == 204
    assert db_session.get(Event, booked.id) is not None
