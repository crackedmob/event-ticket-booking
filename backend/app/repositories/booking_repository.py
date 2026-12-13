"""Database access for bookings."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking


def add(db: Session, booking: Booking) -> None:
    """Stage a booking; the caller commits so seats and booking change together."""
    db.add(booking)


def list_for_user(db: Session, user_id: int) -> list[Booking]:
    """A user's bookings, newest first."""
    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(db.scalars(query))
