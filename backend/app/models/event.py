"""The Event table."""

import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import Money, UTCDateTime


class EventCategory(enum.StrEnum):
    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


class Event(Base):
    __tablename__ = "events"
    # The database refuses impossible values even if application code has a bug.
    __table_args__ = (
        CheckConstraint("seats_available >= 0", name="ck_events_seats_available_non_negative"),
        CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[EventCategory] = mapped_column(
        Enum(
            EventCategory,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        )
    )
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    ticket_price: Mapped[Decimal] = mapped_column(Money)
    seats_available: Mapped[int]
