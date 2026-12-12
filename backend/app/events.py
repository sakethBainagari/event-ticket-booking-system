from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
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


def save_event(session, statement):
    try:
        event = session.scalar(statement.returning(Event))
        if event is None:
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


@router.get("", dependencies=[Depends(get_current_user)])
def list_events(session: Database) -> list[EventResponse]:
    statement = select(Event).where(Event.event_datetime > datetime.now(timezone.utc))
    return session.scalars(statement.order_by(Event.event_datetime, Event.id)).all()


@router.put("/{id}", dependencies=admin_only)
def update_event(id: EventId, data: EventData, session: Database) -> EventResponse:
    return save_event(session, update(Event).where(Event.id == id).values(**data.model_dump()))


@router.delete("/{id}", status_code=204, dependencies=admin_only)
def delete_event(id: EventId, session: Database):
    result = session.execute(delete(Event).where(Event.id == id))
    if not result.rowcount:
        raise HTTPException(404, "Event not found")
    session.commit()


@router.post("/{id}/add-seats", dependencies=admin_only)
def add_seats(id: EventId, data: SeatAddition, session: Database) -> EventResponse:
    statement = update(Event).where(Event.id == id).values(seats_available=Event.seats_available + data.seats)
    return save_event(session, statement)
