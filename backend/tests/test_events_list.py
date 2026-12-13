"""GET /api/events (upcoming events, for any logged-in user)"""

from datetime import UTC, datetime, timedelta

URL = "/api/events"


def test_lists_upcoming_events_soonest_first(client, user_headers, make_event):
    now = datetime.now(UTC)
    later = make_event(name="Later", starts_at=now + timedelta(days=10))
    make_event(name="Already over", starts_at=now - timedelta(days=1))
    sooner = make_event(name="Sooner", starts_at=now + timedelta(days=2))

    response = client.get(URL, headers=user_headers)

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [sooner.id, later.id]


def test_an_event_that_has_already_started_is_not_listed(client, user_headers, make_event):
    make_event(starts_at=datetime.now(UTC) - timedelta(minutes=1))

    assert client.get(URL, headers=user_headers).json() == []


def test_listed_events_carry_their_details(client, user_headers, make_event):
    event = make_event(event_code="ROCK-1", name="Rock Show", venue="Arena")

    [listed] = client.get(URL, headers=user_headers).json()

    assert listed["id"] == event.id
    assert listed["event_code"] == "ROCK-1"
    assert listed["name"] == "Rock Show"
    assert listed["venue"] == "Arena"
    assert listed["category"] == "concert"
    assert listed["ticket_price"] == 100.0
    assert listed["seats_available"] == 50
    assert datetime.fromisoformat(listed["starts_at"]) == event.starts_at


def test_sold_out_events_are_still_listed(client, user_headers, make_event):
    sold_out = make_event(seats_available=0)

    assert [event["id"] for event in client.get(URL, headers=user_headers).json()] == [sold_out.id]


def test_an_empty_list_is_returned_when_there_are_no_events(client, user_headers):
    assert client.get(URL, headers=user_headers).json() == []


def test_listing_requires_login(client):
    assert client.get(URL).status_code == 401
