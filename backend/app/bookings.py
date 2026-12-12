from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.auth import Database, get_current_user
from app.events import EventId, MAX_INTEGER
from app.models import Booking, Event, User

router = APIRouter(prefix="/api")
CurrentUser = Annotated[User, Depends(get_current_user)]


class TicketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tickets: int = Field(strict=True, gt=0, le=MAX_INTEGER)


@contextmanager
def inventory_transaction(session: Session):
    # Reserve the SQLite writer before reading any inventory, price or booking state.
    session.execute(text("BEGIN IMMEDIATE"))
    try:
        yield
        session.commit()
    except Exception:
        session.rollback()
        raise


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc)


def booking_details(booking: Booking, event: Event) -> dict:
    return dict(
        id=booking.id, event_id=event.id, event_code=event.event_code, event_name=event.name,
        venue=event.venue, category=event.category, event_datetime=utc(event.event_datetime),
        tickets=booking.tickets, ticket_price_at_booking=booking.ticket_price_at_booking,
        total_price=booking.total_price, booked_at=utc(booking.booked_at), status=booking.status,
        cancelled_at=utc(booking.cancelled_at) if booking.cancelled_at else None,
    )


@router.post("/events/{id}/book", status_code=201)
def book_event(id: EventId, data: TicketRequest, session: Database, user: CurrentUser):
    with inventory_transaction(session):
        event = session.get(Event, id)
        if event is None:
            raise HTTPException(404, "Event not found")
        now = datetime.now(timezone.utc)
        if utc(event.event_datetime) <= now:
            raise HTTPException(409, "Event has already started")
        if event.seats_available < data.tickets:
            raise HTTPException(409, "Insufficient available seats")
        total = event.ticket_price * data.tickets
        if total > MAX_INTEGER:
            raise HTTPException(422, "Total price exceeds supported range")
        event.seats_available -= data.tickets
        session.flush()
        booking = Booking(user_id=user.id, event_id=id, tickets=data.tickets,
                          ticket_price_at_booking=event.ticket_price, total_price=total,
                          booked_at=now, status="confirmed")
        session.add(booking)
        session.flush()
        return booking_details(booking, event)


@router.get("/bookings/me")
def my_bookings(session: Database, user: CurrentUser):
    query = (select(Booking, Event).join(Event).where(Booking.user_id == user.id)
             .order_by(Booking.booked_at.desc(), Booking.id.desc()))
    return [booking_details(booking, event) for booking, event in session.execute(query)]


@router.post("/bookings/{id}/cancel")
def cancel_booking(id: EventId, session: Database, user: CurrentUser):
    with inventory_transaction(session):
        booking = session.scalar(select(Booking).where(Booking.id == id, Booking.user_id == user.id))
        if booking is None:
            raise HTTPException(404, "Booking not found")
        if booking.status != "confirmed":
            raise HTTPException(409, "Booking is already cancelled")
        event = session.get(Event, booking.event_id)
        now = datetime.now(timezone.utc)
        if utc(event.event_datetime) <= now:
            raise HTTPException(409, "Event has already started")
        if event.seats_available + booking.tickets > MAX_INTEGER:
            raise HTTPException(409, "Seat total exceeds supported range")
        booking.status = "cancelled"
        booking.cancelled_at = now
        session.flush()
        event.seats_available += booking.tickets
        return booking_details(booking, event)
