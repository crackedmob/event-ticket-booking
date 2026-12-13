"""Database access for bookings."""

from sqlalchemy.orm import Session

from app.models.booking import Booking


def add(db: Session, booking: Booking) -> None:
    """Stage a booking; the caller commits so seats and booking change together."""
    db.add(booking)
