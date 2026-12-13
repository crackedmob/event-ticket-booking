"""Database access for bookings."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus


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


def get_by_id(db: Session, booking_id: int) -> Booking | None:
    return db.get(Booking, booking_id)


def mark_cancelled(db: Session, booking_id: int, cancelled_at: datetime) -> bool:
    """Flip a booking from confirmed to cancelled, but only if it is still confirmed.

    The check and the change are one statement, so the same booking can never be
    cancelled twice. Does not commit. Returns False if it was already cancelled.
    """
    result = db.execute(
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == BookingStatus.CONFIRMED)
        .values(status=BookingStatus.CANCELLED, cancelled_at=cancelled_at)
    )
    return result.rowcount == 1


def exists_for_event(db: Session, event_id: int) -> bool:
    """True if anyone ever booked this event, cancelled bookings included."""
    return db.scalar(select(Booking.id).where(Booking.event_id == event_id).limit(1)) is not None
