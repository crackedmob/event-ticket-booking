"""Event endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, get_current_user, require_admin
from app.models.event import Event
from app.schemas.event import AddSeatsRequest, EventCreate, EventRead, EventSearchParams
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])

CODE_TAKEN = HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event code already exists")
NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")


@router.post(
    "",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_event(data: EventCreate, db: DbSession) -> Event:
    try:
        return event_service.create_event(db, data)
    except event_service.EventCodeAlreadyExistsError:
        raise CODE_TAKEN from None


@router.get("", response_model=list[EventRead], dependencies=[Depends(get_current_user)])
def list_events(db: DbSession) -> list[Event]:
    """Every upcoming event, soonest first."""
    return event_service.search_events(db, EventSearchParams())


@router.get("/search", response_model=list[EventRead], dependencies=[Depends(get_current_user)])
def search_events(params: Annotated[EventSearchParams, Query()], db: DbSession) -> list[Event]:
    """Upcoming events that match every filter given."""
    return event_service.search_events(db, params)


@router.put("/{event_id}", response_model=EventRead, dependencies=[Depends(require_admin)])
def update_event(event_id: int, data: EventCreate, db: DbSession) -> Event:
    try:
        return event_service.update_event(db, event_id, data)
    except event_service.EventNotFoundError:
        raise NOT_FOUND from None
    except event_service.EventCodeAlreadyExistsError:
        raise CODE_TAKEN from None


@router.delete(
    "/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)]
)
def delete_event(event_id: int, db: DbSession) -> None:
    try:
        event_service.delete_event(db, event_id)
    except event_service.EventNotFoundError:
        raise NOT_FOUND from None
    except event_service.EventHasBookingsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event has bookings and cannot be deleted",
        ) from None


@router.post(
    "/{event_id}/add-seats", response_model=EventRead, dependencies=[Depends(require_admin)]
)
def add_seats(event_id: int, data: AddSeatsRequest, db: DbSession) -> Event:
    try:
        return event_service.add_seats(db, event_id, data.seats)
    except event_service.EventNotFoundError:
        raise NOT_FOUND from None
