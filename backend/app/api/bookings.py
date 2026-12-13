"""Booking endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.models.booking import Booking
from app.schemas.booking import BookingRead, BookRequest
from app.services import booking_service

router = APIRouter(tags=["bookings"])


@router.post(
    "/api/events/{event_id}/book", response_model=BookingRead, status_code=status.HTTP_201_CREATED
)
def book_event(event_id: int, data: BookRequest, user: CurrentUser, db: DbSession) -> Booking:
    try:
        return booking_service.book_tickets(db, user, event_id, data.tickets)
    except booking_service.EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found") from None
    except booking_service.EventAlreadyStartedError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Event has already started") from None
    except booking_service.NotEnoughSeatsError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Not enough seats available") from None


@router.get("/api/bookings/me", response_model=list[BookingRead])
def my_bookings(user: CurrentUser, db: DbSession) -> list[Booking]:
    """The logged-in user's bookings, newest first."""
    return booking_service.list_my_bookings(db, user)


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingRead)
def cancel_booking(booking_id: int, user: CurrentUser, db: DbSession) -> Booking:
    try:
        return booking_service.cancel_booking(db, user, booking_id)
    except booking_service.BookingNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found") from None
    except booking_service.NotYourBookingError:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "You can only cancel your own bookings"
        ) from None
    except booking_service.EventAlreadyStartedError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Event has already started") from None
    except booking_service.BookingAlreadyCancelledError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Booking is already cancelled") from None
