"""GET /api/events/search"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.models.event import EventCategory

URL = "/api/events/search"


def search(client, headers, **params):
    return client.get(URL, params=params, headers=headers)


def ids(response) -> list[int]:
    return [event["id"] for event in response.json()]


def test_without_filters_all_upcoming_events_are_returned_soonest_first(
    client, user_headers, make_event
):
    now = datetime.now(UTC)
    later = make_event(starts_at=now + timedelta(days=5))
    sooner = make_event(starts_at=now + timedelta(days=1))

    assert ids(search(client, user_headers)) == [sooner.id, later.id]


def test_events_that_have_started_are_never_returned(client, user_headers, make_event):
    make_event(name="Jazz Yesterday", starts_at=datetime.now(UTC) - timedelta(days=1))
    upcoming = make_event(name="Jazz Tomorrow")

    assert ids(search(client, user_headers, name="jazz")) == [upcoming.id]


def test_name_matches_part_of_the_name_ignoring_case(client, user_headers, make_event):
    jazz = make_event(name="Midnight Jazz Night")
    make_event(name="Rock Show")

    assert ids(search(client, user_headers, name="jAZZ")) == [jazz.id]


def test_venue_matches_part_of_the_venue_ignoring_case(client, user_headers, make_event):
    arena = make_event(venue="City Arena")
    make_event(venue="Blue Hall")

    assert ids(search(client, user_headers, venue="arena")) == [arena.id]


def test_category_must_match_exactly(client, user_headers, make_event):
    theatre = make_event(category=EventCategory.THEATRE)
    make_event(category=EventCategory.SPORTS)

    assert ids(search(client, user_headers, category="theatre")) == [theatre.id]


def test_unknown_category_is_rejected(client, user_headers):
    assert search(client, user_headers, category="festival").status_code == 422


def test_date_range_includes_both_ends(client, user_headers, make_event):
    base = datetime.now(UTC).replace(microsecond=0)
    day3 = make_event(starts_at=base + timedelta(days=3))
    day6 = make_event(starts_at=base + timedelta(days=6))
    day9 = make_event(starts_at=base + timedelta(days=9))

    after = search(client, user_headers, date_from=day6.starts_at.isoformat())
    before = search(client, user_headers, date_to=day6.starts_at.isoformat())
    between = search(
        client,
        user_headers,
        date_from=day3.starts_at.isoformat(),
        date_to=day6.starts_at.isoformat(),
    )

    assert ids(after) == [day6.id, day9.id]
    assert ids(before) == [day3.id, day6.id]
    assert ids(between) == [day3.id, day6.id]


def test_a_date_without_a_time_zone_is_read_as_utc(client, user_headers, make_event):
    base = datetime.now(UTC).replace(microsecond=0)
    make_event(starts_at=base + timedelta(days=3))
    day6 = make_event(starts_at=base + timedelta(days=6))

    response = search(
        client, user_headers, date_from=day6.starts_at.replace(tzinfo=None).isoformat()
    )

    assert ids(response) == [day6.id]


def test_price_range_includes_both_ends(client, user_headers, make_event):
    cheap = make_event(ticket_price=Decimal("50.00"))
    middle = make_event(ticket_price=Decimal("100.00"))
    dear = make_event(ticket_price=Decimal("150.00"))

    assert ids(search(client, user_headers, price_min="100")) == [middle.id, dear.id]
    assert ids(search(client, user_headers, price_max="100")) == [cheap.id, middle.id]
    assert ids(search(client, user_headers, price_min="60", price_max="120")) == [middle.id]


def test_filters_combine(client, user_headers, make_event):
    match = make_event(
        name="Jazz Night", category=EventCategory.CONCERT, ticket_price=Decimal("80.00")
    )
    make_event(name="Jazz Brunch", category=EventCategory.CONCERT, ticket_price=Decimal("300.00"))
    make_event(name="Jazz Talk", category=EventCategory.CONFERENCE, ticket_price=Decimal("80.00"))

    response = search(client, user_headers, name="jazz", category="concert", price_max="100")

    assert ids(response) == [match.id]


def test_search_text_is_matched_literally(client, user_headers, make_event):
    sale = make_event(name="50% Off Sale")
    make_event(name="Winter Gala")

    assert ids(search(client, user_headers, name="50%")) == [sale.id]
    assert ids(search(client, user_headers, name="_")) == []


def test_blank_filters_are_ignored(client, user_headers, make_event):
    event = make_event()

    assert ids(search(client, user_headers, name="", venue="   ")) == [event.id]


@pytest.mark.parametrize(
    "params",
    [
        {"price_min": "200", "price_max": "100"},
        {"price_min": "-1"},
        {"price_max": "10.123"},
        {"price_min": "abc"},
        {"date_from": "2031-01-02T00:00:00+00:00", "date_to": "2031-01-01T00:00:00+00:00"},
        {"date_from": "not-a-date"},
    ],
)
def test_invalid_filters_are_rejected(client, user_headers, params):
    assert search(client, user_headers, **params).status_code == 422


def test_search_requires_login(client):
    assert client.get(URL).status_code == 401
