"""Booking rules."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.user import User
from app.repositories import booking_repository, event_repository


class EventNotFoundError(Exception):
    """There is no event with this id."""


class EventAlreadyStartedError(Exception):
    """Tickets can only be booked before the event starts."""


class NotEnoughSeatsError(Exception):
    """Fewer seats are left than were asked for."""


class BookingNotFoundError(Exception):
    """There is no booking with this id."""


class NotYourBookingError(Exception):
    """Users may only cancel their own bookings."""


class BookingAlreadyCancelledError(Exception):
    """The booking was cancelled before."""


def book_tickets(db: Session, user: User, event_id: int, tickets: int) -> Booking:
    event = event_repository.get_by_id(db, event_id)
    if event is None:
        raise EventNotFoundError(event_id)
    if event.starts_at <= datetime.now(UTC):
        raise EventAlreadyStartedError(event_id)

    # Seats and booking are saved in one transaction: either both happen or neither.
    if not event_repository.reserve_seats(db, event_id, tickets):
        db.rollback()
        raise NotEnoughSeatsError(event_id)
    booking = Booking(
        user_id=user.id,
        event_id=event_id,
        tickets=tickets,
        total_price=event.ticket_price * tickets,
    )
    booking_repository.add(db, booking)
    db.commit()
    db.refresh(event)
    db.refresh(booking)
    return booking


def list_my_bookings(db: Session, user: User) -> list[Booking]:
    return booking_repository.list_for_user(db, user.id)


def cancel_booking(db: Session, user: User, booking_id: int) -> Booking:
    booking = booking_repository.get_by_id(db, booking_id)
    if booking is None:
        raise BookingNotFoundError(booking_id)
    if booking.user_id != user.id:
        raise NotYourBookingError(booking_id)
    now = datetime.now(UTC)
    if booking.event.starts_at <= now:
        raise EventAlreadyStartedError(booking.event_id)

    # Cancelling and returning the seats are one transaction.
    if not booking_repository.mark_cancelled(db, booking_id, now):
        db.rollback()
        raise BookingAlreadyCancelledError(booking_id)
    event_repository.release_seats(db, booking.event_id, booking.tickets)
    db.commit()
    db.refresh(booking)
    return booking
