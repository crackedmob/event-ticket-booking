"""PUT and DELETE /api/events/{id} (admin only)"""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select

from app.models.event import Event, EventCategory

NEW_DETAILS = {
    "event_code": "NEW-CODE",
    "name": "Renamed Show",
    "venue": "New Venue",
    "category": "theatre",
    "starts_at": "2031-06-01T19:00:00+00:00",
    "ticket_price": 250.75,
    "seats_available": 80,
}


def url(event_id: int) -> str:
    return f"/api/events/{event_id}"


def test_admin_can_replace_an_events_details(client, admin_headers, make_event, db_session):
    event = make_event()

    response = client.put(url(event.id), json=NEW_DETAILS, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["id"] == event.id
    assert response.json()["event_code"] == "NEW-CODE"
    assert response.json()["ticket_price"] == 250.75
    db_session.refresh(event)
    assert event.event_code == "NEW-CODE"
    assert event.name == "Renamed Show"
    assert event.venue == "New Venue"
    assert event.category is EventCategory.THEATRE
    assert event.starts_at == datetime(2031, 6, 1, 19, 0, tzinfo=UTC)
    assert event.ticket_price == Decimal("250.75")
    assert event.seats_available == 80


def test_an_event_can_keep_its_own_code(client, admin_headers, make_event):
    event = make_event(event_code="KEEP-ME")

    response = client.put(
        url(event.id), json={**NEW_DETAILS, "event_code": "keep-me"}, headers=admin_headers
    )

    assert response.status_code == 200


def test_another_events_code_is_rejected_ignoring_case(
    client, admin_headers, make_event, db_session
):
    event = make_event(event_code="MINE-1")
    make_event(event_code="TAKEN-1")

    response = client.put(
        url(event.id), json={**NEW_DETAILS, "event_code": "taken-1"}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Event code already exists"}
    db_session.refresh(event)
    assert event.event_code == "MINE-1"
    assert event.name != "Renamed Show"


def test_updating_an_unknown_event_is_404(client, admin_headers):
    response = client.put(url(9999), json=NEW_DETAILS, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


def test_update_rejects_invalid_input(client, admin_headers, make_event):
    event = make_event()

    response = client.put(
        url(event.id), json={**NEW_DETAILS, "ticket_price": -5}, headers=admin_headers
    )

    assert response.status_code == 422


def test_regular_user_cannot_update(client, user_headers, make_event):
    event = make_event()

    assert client.put(url(event.id), json=NEW_DETAILS, headers=user_headers).status_code == 403


def test_anonymous_cannot_update(client, make_event):
    event = make_event()

    assert client.put(url(event.id), json=NEW_DETAILS).status_code == 401


def test_admin_can_delete_an_event(client, admin_headers, make_event, db_session):
    event = make_event()

    response = client.delete(url(event.id), headers=admin_headers)

    assert response.status_code == 204
    assert response.content == b""
    assert db_session.scalars(select(Event)).all() == []


def test_deleting_an_unknown_event_is_404(client, admin_headers):
    response = client.delete(url(9999), headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


def test_regular_user_cannot_delete(client, user_headers, make_event, db_session):
    event = make_event()

    assert client.delete(url(event.id), headers=user_headers).status_code == 403
    assert len(db_session.scalars(select(Event)).all()) == 1


def test_anonymous_cannot_delete(client, make_event):
    event = make_event()

    assert client.delete(url(event.id)).status_code == 401
