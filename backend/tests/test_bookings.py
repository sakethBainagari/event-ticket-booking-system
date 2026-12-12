from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.database import Base
from app.main import app
from app.models import Event, User
from app.tokens import issue_token

FUTURE = datetime(2099, 6, 1, tzinfo=timezone.utc)
PAST = datetime(2000, 6, 1, tzinfo=timezone.utc)
MAX_INT = 2**63 - 1
ME = "/api/bookings/me"


@pytest.fixture
def roles(auth_engine):
    Base.metadata.create_all(auth_engine)
    headers = {}
    with Session(auth_engine) as db:
        for name in ("owner", "other", "admin"):
            user = User(name=name, email=f"{name}@example.org", password_hash="unused",
                        role="admin" if name == "admin" else "user")
            db.add(user)
            db.flush()
            headers[name] = {"Authorization": f"Bearer {issue_token(user.id)}"}
        db.add(Event(id=1, event_code="LIVE", name="Live music", venue="Hall", category="Music",
                     event_datetime=FUTURE, ticket_price=1250, seats_available=4))
        db.commit()
    return headers


def book(client, roles, tickets=1, event_id=1, **extra):
    return client.post(f"/api/events/{event_id}/book", headers=roles["owner"],
                       json={"tickets": tickets, **extra})


def reserve(client, roles, tickets=1):
    response = book(client, roles, tickets)
    assert response.status_code in (200, 201), response.text
    return response.json()["id"]


def cancel(client, roles, booking_id, actor="owner"):
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=roles[actor])


def history(client, roles, actor="owner"):
    response = client.get(ME, headers=roles[actor])
    assert response.status_code == 200, response.text
    return response.json()


def seats(engine):
    with Session(engine) as db:
        return db.scalar(select(Event.seats_available).where(Event.id == 1))


def edit(engine, **values):
    with engine.begin() as connection:
        connection.execute(update(Event).where(Event.id == 1).values(**values))


@pytest.mark.parametrize("tickets", [1, 2, 4])
def test_confirmed_booking(client, roles, auth_engine, tickets):
    booking_id = reserve(client, roles, tickets)
    assert seats(auth_engine) == 4 - tickets
    edit(auth_engine, ticket_price=9876)
    row, = history(client, roles)
    expected = dict(id=booking_id, event_id=1, event_code="LIVE", event_name="Live music",
                    venue="Hall", category="Music", tickets=tickets, ticket_price_at_booking=1250,
                    total_price=1250 * tickets, status="confirmed", cancelled_at=None)
    assert {k: row[k] for k in expected} == expected
    assert datetime.fromisoformat(row["event_datetime"]) == FUTURE
    assert datetime.fromisoformat(row["booked_at"]).utcoffset().total_seconds() == 0
    assert not {"password_hash", "email", "password"} & row.keys()
    assert history(client, roles, "other") == []
    with Session(auth_engine) as db:
        record = db.get(models.Booking, booking_id)
        assert record.user_id == db.scalar(select(User.id).where(User.name == "owner"))
        assert record.ticket_price_at_booking == 1250


@pytest.mark.parametrize("tickets", [0, -1, 1.5, True, "2", MAX_INT + 1])
def test_invalid_quantity(client, roles, auth_engine, tickets):
    assert book(client, roles, tickets).status_code == 422
    assert seats(auth_engine) == 4 and history(client, roles) == []


@pytest.mark.parametrize("values", [
    {"seats_available": 1}, {"seats_available": 0}, {"event_datetime": PAST},
    {"ticket_price": MAX_INT},
])
def test_booking_rejection_is_atomic(client, roles, auth_engine, values):
    edit(auth_engine, **values)
    before = seats(auth_engine)
    assert book(client, roles, 2).status_code in (400, 409, 422)
    assert seats(auth_engine) == before and history(client, roles) == []


def test_forged_booking_fields(client, roles):
    response = book(client, roles, user_id=999, total_price=0, ticket_price_at_booking=0)
    if response.status_code == 422:
        assert history(client, roles) == []
    else:
        assert response.status_code in (200, 201)
        row, = history(client, roles)
        assert row["total_price"] == row["ticket_price_at_booking"] == 1250


def test_missing_records_and_empty_history(client, roles):
    assert history(client, roles) == []
    assert book(client, roles, event_id=999).status_code == 404
    assert cancel(client, roles, 999).status_code == 404


@pytest.mark.parametrize("method,path", [
    ("GET", ME), ("POST", "/api/events/1/book"), ("POST", "/api/bookings/1/cancel"),
])
def test_authentication_required(client, method, path):
    assert client.request(method, path, json={"tickets": 1}).status_code == 401


def test_cancel_preserves_history(client, roles, auth_engine):
    key = reserve(client, roles, 2)
    original, = history(client, roles)
    assert cancel(client, roles, key, "other").status_code in (403, 404)
    assert seats(auth_engine) == 2 and history(client, roles) == [original]
    assert cancel(client, roles, key).is_success
    assert cancel(client, roles, key).status_code in (400, 409)
    row, = history(client, roles)
    assert datetime.fromisoformat(row["cancelled_at"]).utcoffset().total_seconds() == 0
    assert row == original | {"status": "cancelled", "cancelled_at": row["cancelled_at"]}
    assert seats(auth_engine) == 4


@pytest.mark.parametrize("values", [{"event_datetime": PAST}, {"seats_available": MAX_INT}])
def test_failed_cancellation_preserves_booking(client, roles, auth_engine, values):
    key = reserve(client, roles)
    edit(auth_engine, **values)
    before = seats(auth_engine)
    assert cancel(client, roles, key).status_code in (400, 409, 422)
    row, = history(client, roles)
    assert row["status"] == "confirmed" and row["cancelled_at"] is None
    assert seats(auth_engine) == before


def test_history_order(client, roles, auth_engine):
    ids = [reserve(client, roles) for _ in range(3)]
    with auth_engine.begin() as conn:
        conn.execute(update(models.Booking).values(booked_at=PAST))
        conn.execute(update(models.Booking).where(models.Booking.id == ids[0]).values(booked_at=FUTURE))
    assert [row["id"] for row in history(client, roles)] == [ids[0], ids[2], ids[1]]


@pytest.mark.parametrize("cancel_first", [False, True])
def test_deletion_protects_history(client, roles, auth_engine, cancel_first):
    key = reserve(client, roles)
    if cancel_first:
        assert cancel(client, roles, key).is_success
    before = history(client, roles)
    with pytest.raises(IntegrityError), auth_engine.begin() as conn:
        conn.execute(delete(Event).where(Event.id == 1))
    assert client.delete("/api/events/1", headers=roles["admin"]).status_code == 409
    assert history(client, roles) == before


@pytest.mark.parametrize("operation", ["book", "cancel"])
def test_transaction_rollback(client, roles, auth_engine, operation):
    booking = models.Booking
    key = reserve(client, roles) if operation == "cancel" else None
    before = history(client, roles)
    available = seats(auth_engine)
    target = f"INSERT ON {booking.__tablename__}" if key is None else "UPDATE OF seats_available ON events"
    with auth_engine.begin() as conn:
        conn.exec_driver_sql(f"CREATE TRIGGER fail_write BEFORE {target} BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with TestClient(app, raise_server_exceptions=False) as http:
        response = book(http, roles) if key is None else cancel(http, roles, key)
    assert response.status_code >= 400
    assert seats(auth_engine) == available and history(client, roles) == before


def race(*requests):
    barrier = Barrier(len(requests))

    def send(request):
        with TestClient(app) as http:
            barrier.wait(timeout=10)
            return request(http).status_code

    with ThreadPoolExecutor(max_workers=len(requests)) as pool:
        return list(pool.map(send, requests))


def test_concurrent_bookings_and_cancellations(client, roles, auth_engine):
    statuses = race(*[lambda http: book(http, roles, 3)] * 3)
    assert sum(code in (200, 201) for code in statuses) == 1
    assert all(code in (200, 201, 400, 409) for code in statuses)
    row, = history(client, roles)
    assert seats(auth_engine) == 1
    statuses = race(*[lambda http: cancel(http, roles, row["id"])] * 3)
    assert sum(200 <= code < 300 for code in statuses) == 1
    assert all(code in (200, 204, 400, 409) for code in statuses)
    assert seats(auth_engine) == 4


def test_concurrent_addition_and_booking(roles, auth_engine):
    booked, added = race(lambda http: book(http, roles, 2),
                         lambda http: http.post("/api/events/1/add-seats", headers=roles["admin"], json={"seats": 5}))
    assert booked in (200, 201) and added == 200
    assert seats(auth_engine) == 7


def test_booking_racing_deletion(client, roles, auth_engine):
    booked, deleted = race(lambda http: book(http, roles),
                           lambda http: http.delete("/api/events/1", headers=roles["admin"]))
    rows = history(client, roles)
    if deleted == 204:
        assert booked == 404 and rows == [] and seats(auth_engine) is None
    else:
        assert deleted == 409 and booked in (200, 201)
        assert len(rows) == 1 and seats(auth_engine) == 3


def test_admin_inventory_replacement_then_cancellation(client, roles, auth_engine):
    key = reserve(client, roles, 2)
    payload = dict(event_code="LIVE", name="Live music", venue="Hall", category="Music",
                   event_datetime=FUTURE.isoformat(), ticket_price=5000, seats_available=10)
    assert client.put("/api/events/1", headers=roles["admin"], json=payload).status_code == 200
    assert cancel(client, roles, key).is_success
    assert seats(auth_engine) == 12
    row, = history(client, roles)
    assert row["total_price"] == 2500 and row["ticket_price_at_booking"] == 1250


def test_booking_database_constraints(roles, auth_engine):
    booking = models.Booking
    with Session(auth_engine) as db:
        owner = db.scalar(select(User.id).where(User.name == "owner"))
        values = dict(user_id=owner, event_id=1, tickets=1, ticket_price_at_booking=1250,
                      total_price=1250, booked_at=PAST, status="confirmed", cancelled_at=None)
        db.add(booking(**values))
        db.commit()
        for change in ({"tickets": 0}, {"tickets": 1.5}, {"ticket_price_at_booking": -1},
                       {"total_price": -1}, {"status": "unknown"}, {"user_id": 999}, {"event_id": 999}):
            db.add(booking(**(values | change)))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
