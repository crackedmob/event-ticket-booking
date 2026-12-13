"""POST /api/events/{id}/add-seats (admin only)"""

import pytest


def url(event_id: int) -> str:
    return f"/api/events/{event_id}/add-seats"


def test_admin_can_add_seats(client, admin_headers, make_event, db_session):
    event = make_event(seats_available=100)

    response = client.post(url(event.id), json={"seats": 50}, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["id"] == event.id
    assert response.json()["seats_available"] == 150
    db_session.refresh(event)
    assert event.seats_available == 150


def test_seats_accumulate_over_several_calls(client, admin_headers, make_event):
    event = make_event(seats_available=10)

    client.post(url(event.id), json={"seats": 5}, headers=admin_headers)
    response = client.post(url(event.id), json={"seats": 7}, headers=admin_headers)

    assert response.json()["seats_available"] == 22


def test_a_sold_out_event_can_get_more_seats(client, admin_headers, make_event):
    event = make_event(seats_available=0)

    response = client.post(url(event.id), json={"seats": 3}, headers=admin_headers)

    assert response.json()["seats_available"] == 3


@pytest.mark.parametrize("seats", [0, -5, 1.5, "5", True, None])
def test_seats_must_be_a_whole_number_of_at_least_one(
    client, admin_headers, make_event, db_session, seats
):
    event = make_event(seats_available=10)

    response = client.post(url(event.id), json={"seats": seats}, headers=admin_headers)

    assert response.status_code == 422
    db_session.refresh(event)
    assert event.seats_available == 10


def test_the_seats_field_is_required(client, admin_headers, make_event):
    event = make_event()

    assert client.post(url(event.id), json={}, headers=admin_headers).status_code == 422


def test_adding_seats_to_an_unknown_event_is_404(client, admin_headers):
    response = client.post(url(9999), json={"seats": 5}, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


def test_regular_user_cannot_add_seats(client, user_headers, make_event):
    event = make_event()

    assert client.post(url(event.id), json={"seats": 5}, headers=user_headers).status_code == 403


def test_anonymous_cannot_add_seats(client, make_event):
    event = make_event()

    assert client.post(url(event.id), json={"seats": 5}).status_code == 401
