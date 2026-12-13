"""Event endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import DbSession, require_admin
from app.models.event import Event
from app.schemas.event import EventCreate, EventRead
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
