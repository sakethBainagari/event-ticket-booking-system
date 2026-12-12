from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')", name="valid_user_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(server_default="user")
    created_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("ticket_price >= 0 AND typeof(ticket_price) = 'integer'", name="valid_ticket_price"),
        CheckConstraint("seats_available >= 0 AND typeof(seats_available) = 'integer'", name="valid_seats"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    venue: Mapped[str]
    category: Mapped[str]
    event_datetime: Mapped[datetime]
    ticket_price: Mapped[int]
    seats_available: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.current_timestamp(), onupdate=func.current_timestamp()
    )


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("typeof(tickets) = 'integer' AND tickets > 0", name="valid_tickets"),
        CheckConstraint("typeof(ticket_price_at_booking) = 'integer' AND ticket_price_at_booking >= 0",
                        name="valid_booking_price"),
        CheckConstraint("typeof(total_price) = 'integer' AND total_price = tickets * ticket_price_at_booking",
                        name="valid_booking_total"),
        CheckConstraint("(status = 'confirmed' AND cancelled_at IS NULL) OR "
                        "(status = 'cancelled' AND cancelled_at IS NOT NULL)", name="valid_booking_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="RESTRICT"), index=True)
    tickets: Mapped[int]
    ticket_price_at_booking: Mapped[int]
    total_price: Mapped[int]
    booked_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())
    status: Mapped[str] = mapped_column(server_default="confirmed")
    cancelled_at: Mapped[datetime | None]
