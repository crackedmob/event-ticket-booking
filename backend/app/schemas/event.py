"""Request and response shapes for events."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StringConstraints,
)

from app.models.event import EventCategory

# Prices are exact Decimals inside the app but plain JSON numbers on the wire.
Price = Annotated[
    Decimal,
    Field(ge=0, max_digits=10, decimal_places=2),
    PlainSerializer(float, return_type=float, when_used="json"),
]
EventCode = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30, to_upper=True)
]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
SeatCount = Annotated[int, Field(strict=True, ge=0)]


class EventCreate(BaseModel):
    """Everything an admin provides about an event (also used to replace it on update)."""

    event_code: EventCode
    name: Text
    venue: Text
    category: EventCategory
    starts_at: AwareDatetime
    ticket_price: Price
    seats_available: SeatCount


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: EventCategory
    starts_at: datetime
    ticket_price: Price
    seats_available: int
