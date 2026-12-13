"""GET /api/bookings/me"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.models.booking import BookingStatus

URL = "/api/bookings/me"


def test_a_user_sees_only_their_own_bookings(
    client, make_event, make_user, make_booking, headers_for
):
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")
    event = make_event()
    mine = make_booking(asha, event)
    make_booking(ravi, event)

    response = client.get(URL, headers=headers_for(asha))

    assert response.status_code == 200
    assert [booking["id"] for booking in response.json()] == [mine.id]


def test_newest_bookings_come_first(client, make_event, make_user, make_booking, headers_for):
    asha = make_user("asha@example.com")
    event = make_event()
    now = datetime.now(UTC)
    old = make_booking(asha, event, booked_at=now - timedelta(days=2))
    new = make_booking(asha, event, booked_at=now - timedelta(hours=1))
    middle = make_booking(asha, event, booked_at=now - timedelta(days=1))

    response = client.get(URL, headers=headers_for(asha))

    assert [booking["id"] for booking in response.json()] == [new.id, middle.id, old.id]


def test_each_booking_carries_its_event_and_price(
    client, make_event, make_user, make_booking, headers_for
):
    asha = make_user("asha@example.com")
    event = make_event(name="Jazz Night", ticket_price=Decimal("80.00"))
    make_booking(asha, event, tickets=3)

    [booking] = client.get(URL, headers=headers_for(asha)).json()

    assert booking["tickets"] == 3
    assert booking["total_price"] == 240.0
    assert booking["status"] == "confirmed"
    assert booking["event"]["name"] == "Jazz Night"
    assert booking["event"]["id"] == event.id


def test_cancelled_bookings_are_still_shown(
    client, make_event, make_user, make_booking, headers_for
):
    asha = make_user("asha@example.com")
    make_booking(asha, make_event(), status=BookingStatus.CANCELLED)

    [booking] = client.get(URL, headers=headers_for(asha)).json()

    assert booking["status"] == "cancelled"


def test_bookings_for_events_that_already_happened_are_shown(
    client, make_event, make_user, make_booking, headers_for
):
    asha = make_user("asha@example.com")
    past = make_event(starts_at=datetime.now(UTC) - timedelta(days=3))
    make_booking(asha, past)

    assert len(client.get(URL, headers=headers_for(asha)).json()) == 1


def test_no_bookings_gives_an_empty_list(client, user_headers):
    assert client.get(URL, headers=user_headers).json() == []


def test_my_bookings_requires_login(client):
    assert client.get(URL).status_code == 401
