"""Event endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, get_current_user, require_admin
from app.models.event import Event
from app.schemas.event import EventCreate, EventRead, EventSearchParams
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])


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
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Event code already exists"
        ) from None


@router.get("", response_model=list[EventRead], dependencies=[Depends(get_current_user)])
def list_events(db: DbSession) -> list[Event]:
    """Every upcoming event, soonest first."""
    return event_service.search_events(db, EventSearchParams())


@router.get(
    "/search", response_model=list[EventRead], dependencies=[Depends(get_current_user)]
)
def search_events(params: Annotated[EventSearchParams, Query()], db: DbSession) -> list[Event]:
    """Upcoming events that match every filter given."""
    return event_service.search_events(db, params)
