"""POST /api/events (admin only)"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.event import Event

URL = "/api/events"
VALID = {
    "event_code": "JAZZ-2030",
    "name": "Jazz Night",
    "venue": "Blue Hall",
    "category": "concert",
    "starts_at": "2030-01-01T18:00:00+05:30",
    "ticket_price": 499.5,
    "seats_available": 100,
}


def test_admin_can_create_an_event(client, admin_headers):
    response = client.post(URL, json=VALID, headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["event_code"] == "JAZZ-2030"
    assert body["name"] == "Jazz Night"
    assert body["venue"] == "Blue Hall"
    assert body["category"] == "concert"
    assert body["ticket_price"] == 499.5
    assert body["seats_available"] == 100
    # 18:00 in IST is 12:30 UTC; the response must describe the same instant.
    assert datetime.fromisoformat(body["starts_at"]) == datetime(2030, 1, 1, 12, 30, tzinfo=UTC)


def test_created_event_is_stored(client, admin_headers, db_session):
    client.post(URL, json=VALID, headers=admin_headers)

    event = db_session.scalars(select(Event)).one()
    assert event.event_code == "JAZZ-2030"
    assert event.ticket_price == Decimal("499.50")
    assert event.starts_at == datetime(2030, 1, 1, 12, 30, tzinfo=UTC)


def test_event_code_is_trimmed_and_uppercased(client, admin_headers):
    response = client.post(URL, json={**VALID, "event_code": "  jazz-2030 "}, headers=admin_headers)

    assert response.json()["event_code"] == "JAZZ-2030"


def test_free_and_sold_out_events_are_allowed(client, admin_headers):
    payload = {**VALID, "ticket_price": 0, "seats_available": 0}

    assert client.post(URL, json=payload, headers=admin_headers).status_code == 201


def test_regular_user_cannot_create_events(client, user_headers, db_session):
    response = client.post(URL, json=VALID, headers=user_headers)

    assert response.status_code == 403
    assert db_session.scalars(select(Event)).all() == []


def test_anonymous_cannot_create_events(client):
    assert client.post(URL, json=VALID).status_code == 401


def test_duplicate_event_code_is_rejected_ignoring_case(client, admin_headers, db_session):
    client.post(URL, json=VALID, headers=admin_headers)

    response = client.post(URL, json={**VALID, "event_code": "jazz-2030"}, headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {"detail": "Event code already exists"}
    assert len(db_session.scalars(select(Event)).all()) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_code", ""),
        ("event_code", "x" * 31),
        ("name", "  "),
        ("venue", ""),
        ("category", "festival"),
        ("starts_at", "2030-01-01T18:00:00"),  # no time zone
        ("starts_at", "not-a-date"),
        ("ticket_price", -1),
        ("ticket_price", 10.123),
        ("ticket_price", "abc"),
        ("seats_available", -1),
        ("seats_available", 1.5),
        ("seats_available", "10"),
    ],
)
def test_invalid_input_is_rejected(client, admin_headers, field, value):
    response = client.post(URL, json={**VALID, field: value}, headers=admin_headers)

    assert response.status_code == 422


def test_missing_fields_are_rejected(client, admin_headers):
    assert client.post(URL, json={}, headers=admin_headers).status_code == 422
