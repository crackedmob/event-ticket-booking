"""Request and response shapes for bookings."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models.booking import BookingStatus
from app.schemas.event import EventRead, Price


class BookRequest(BaseModel):
    """How many tickets to book; must be a whole number of at least one."""

    tickets: Annotated[int, Field(strict=True, ge=1)]


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    tickets: int
    total_price: Price
    status: BookingStatus
    booked_at: datetime
    cancelled_at: datetime | None
    event: EventRead
