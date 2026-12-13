"""Request and response shapes for events."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StringConstraints,
    field_validator,
    model_validator,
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


class AddSeatsRequest(BaseModel):
    """How many seats to add; must be a whole number of at least one."""

    seats: Annotated[int, Field(strict=True, ge=1)]


class EventSearchParams(BaseModel):
    """Optional filters for GET /api/events/search; every filter that is given must match."""

    name: str | None = None
    venue: str | None = None
    category: EventCategory | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    price_min: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    price_max: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)

    @field_validator("name", "venue", mode="before")
    @classmethod
    def blank_means_no_filter(cls, value):
        if isinstance(value, str):
            value = value.strip()
        return value or None

    @field_validator("date_from", "date_to")
    @classmethod
    def assume_utc_when_no_time_zone_is_given(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    @model_validator(mode="after")
    def ranges_must_not_be_inverted(self) -> Self:
        if self.price_min is not None and self.price_max is not None:
            if self.price_min > self.price_max:
                raise ValueError("price_min must not be greater than price_max")
        if self.date_from is not None and self.date_to is not None:
            if self.date_from > self.date_to:
                raise ValueError("date_from must not be later than date_to")
        return self
