from datetime import date, datetime, time, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.auth import Database, get_current_user, require_admin
from app.models import Event

router = APIRouter(prefix="/api/events")
admin_only = [Depends(require_admin)]
MAX_INTEGER = 2**63 - 1
EventId = Annotated[int, Path(gt=0, le=MAX_INTEGER)]
Text = Annotated[str, Field(min_length=1)]
Count = Annotated[int, Field(strict=True, ge=0, le=MAX_INTEGER)]
PriceFilter = Annotated[int | None, Query(ge=0, le=MAX_INTEGER)]


class EventData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    event_code: Text
    name: Text
    venue: Text
    category: Text
    event_datetime: AwareDatetime
    ticket_price: Count
    seats_available: Count

    @field_validator("event_datetime")
    @classmethod
    def normalize_time(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class EventResponse(EventData):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("event_datetime", "created_at", "updated_at", mode="before")
    @classmethod
    def read_utc(cls, value: datetime) -> datetime:
        # SQLite returns stored UTC timestamps without a timezone.
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class SeatAddition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seats: int = Field(strict=True, gt=0, le=MAX_INTEGER)


def save_event(session, statement, *, guarded_event_id=None):
    try:
        event = session.scalar(statement.returning(Event))
        if event is None:
            if guarded_event_id is not None:
                seats = session.scalar(select(Event.seats_available).where(Event.id == guarded_event_id))
                if seats is not None:
                    raise HTTPException(409, {
                        "code": "inventory_changed",
                        "message": "Availability changed. Review the current seat count before saving again.",
                        "current_seats_available": seats,
                    })
            raise HTTPException(404, "Event not found")
        result = EventResponse.model_validate(event)
        session.commit()
        return result
    except IntegrityError as error:
        session.rollback()
        if "UNIQUE constraint failed: events.event_code" in str(error.orig):
            raise HTTPException(409, "Event code already exists") from error
        if "valid_seats" in str(error.orig):
            raise HTTPException(422, "Seat total exceeds supported range") from error
        raise


@router.post("", status_code=201, dependencies=admin_only)
def create_event(data: EventData, session: Database) -> EventResponse:
    return save_event(session, insert(Event).values(**data.model_dump()))


def upcoming_events():
    statement = select(Event).where(Event.event_datetime > datetime.now(timezone.utc))
    return statement.order_by(Event.event_datetime, Event.id)


@router.get("", dependencies=[Depends(get_current_user)])
def list_events(session: Database) -> list[EventResponse]:
    return session.scalars(upcoming_events()).all()


@router.get("/search", dependencies=[Depends(get_current_user)])
def search_events(
    session: Database,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    min_price: PriceFilter = None,
    max_price: PriceFilter = None,
) -> list[EventResponse]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "start_date must be on or before end_date")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "min_price must be less than or equal to max_price")

    statement = upcoming_events()
    if name is not None:
        statement = statement.where(Event.name.icontains(name, autoescape=True))
    if venue is not None:
        statement = statement.where(Event.venue.icontains(venue, autoescape=True))
    if category is not None:
        statement = statement.where(Event.category.collate("NOCASE") == category)
    if start_date:
        statement = statement.where(Event.event_datetime >= datetime.combine(start_date, time.min, timezone.utc))
    if end_date:
        statement = statement.where(Event.event_datetime <= datetime.combine(end_date, time.max, timezone.utc))
    if min_price is not None:
        statement = statement.where(Event.ticket_price >= min_price)
    if max_price is not None:
        statement = statement.where(Event.ticket_price <= max_price)
    return session.scalars(statement).all()


@router.put("/{id}", dependencies=admin_only)
def update_event(id: EventId, data: EventData, session: Database,
                 expected_seats_available: Annotated[int | None, Query(ge=0, le=MAX_INTEGER)] = None) -> EventResponse:
    statement = update(Event).where(Event.id == id)
    if expected_seats_available is not None:
        statement = statement.where(Event.seats_available == expected_seats_available)
    return save_event(session, statement.values(**data.model_dump()),
                      guarded_event_id=id if expected_seats_available is not None else None)


@router.delete("/{id}", status_code=204, dependencies=admin_only)
def delete_event(id: EventId, session: Database):
    try:
        result = session.execute(delete(Event).where(Event.id == id))
    except IntegrityError as error:
        session.rollback()
        if "FOREIGN KEY constraint failed" in str(error.orig):
            raise HTTPException(409, "Event has booking history") from error
        raise
    if not result.rowcount:
        raise HTTPException(404, "Event not found")
    session.commit()


@router.post("/{id}/add-seats", dependencies=admin_only)
def add_seats(id: EventId, data: SeatAddition, session: Database) -> EventResponse:
    statement = update(Event).where(Event.id == id).values(seats_available=Event.seats_available + data.seats)
    return save_event(session, statement)
