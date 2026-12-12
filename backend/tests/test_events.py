import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import User
from app.tokens import issue_token

EVENTS = "/api/events"


@pytest.fixture
def event():
    return dict(event_code="LIVE", name="Live music", venue="Hall", category="Music",
                event_datetime=(datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
                ticket_price=12550, seats_available=4)


@pytest.fixture
def roles(auth_engine):
    Base.metadata.create_all(auth_engine)
    headers = {}
    with Session(auth_engine) as session:
        for role in ("admin", "user"):
            user = User(name=role, email=f"{role}@example.org", password_hash="unused", role=role)
            session.add(user)
            session.flush()
            headers[role] = {"Authorization": f"Bearer {issue_token(user.id)}"}
        session.commit()
    return headers


def create(client, roles, data):
    response = client.post(EVENTS, headers=roles["admin"], json=data)
    assert response.status_code == 201, response.text
    return response.json()


def listing(client, roles):
    response = client.get(EVENTS, headers=roles["user"])
    assert response.status_code == 200
    return response.json()


def test_stale_admin_edit_cannot_restore_a_booked_seat(client, roles, event):
    created = create(client, roles, event)
    url = f"{EVENTS}/{created['id']}"
    snapshot, = listing(client, roles)
    edited = {field: snapshot[field] for field in event}
    edited["venue"] = "New venue"

    # A separate request commits after the editor reads inventory but before it saves.
    booked = client.post(f"{url}/book", headers=roles["user"], json={"tickets": 1})
    assert booked.status_code == 201
    remaining = snapshot["seats_available"] - 1
    assert listing(client, roles)[0]["seats_available"] == remaining

    saved = client.put(url, headers=roles["admin"], json=edited,
                       params={"expected_seats_available": snapshot["seats_available"]})
    after, = listing(client, roles)
    assert (saved.status_code, after["seats_available"], after["venue"]) == (
        409, remaining, snapshot["venue"],
    )


def test_migrated_event_constraints(auth_engine, event):
    from app.models import Event

    # The shared auth fixture creates the users table; start this migration with an empty DB.
    User.__table__.drop(auth_engine)
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=Path(__file__).resolve().parents[1], check=True)
    table = Event.__table__
    assert all(not c["nullable"] for c in inspect(auth_engine).get_columns(table.name))
    values = event | {"event_datetime": datetime.fromisoformat(event["event_datetime"])}
    with Session(auth_engine) as session:
        row = Event(**values)
        session.add(row)
        session.commit()
        assert isinstance(row.id, int) and row.created_at and row.updated_at
        for change in ({}, {"event_code": "OTHER", "ticket_price": -1},
                       {"event_code": "OTHER", "seats_available": -1}):
            session.add(Event(**(values | change)))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()


def test_create_update_and_delete(client, roles, event):
    row = create(client, roles, event)
    url = f"{EVENTS}/{row['id']}"
    updated = event | {"event_code": "NEW", "name": "Updated", "venue": "Stage",
                       "category": "Concert", "ticket_price": 0, "seats_available": 0}
    assert client.put(url, headers=roles["admin"], json=updated).status_code == 200
    saved, = listing(client, roles)
    for key in updated.keys() - {"event_datetime"}:
        assert saved[key] == updated[key]
    assert client.delete(url, headers=roles["admin"]).status_code == 204
    assert listing(client, roles) == []


def test_upcoming_events_sorted_by_utc_instant(client, roles, event):
    now = datetime.now(timezone.utc)
    for code, days in [("LAST", 2), ("PAST", -1), ("FIRST", 1)]:
        instant = (now + timedelta(days=days)).astimezone(timezone(timedelta(hours=5)))
        create(client, roles, event | {"event_code": code, "event_datetime": instant.isoformat()})
    rows = listing(client, roles)
    assert [row["event_code"] for row in rows] == ["FIRST", "LAST"]
    timestamp = datetime.fromisoformat(rows[0]["event_datetime"])
    assert timestamp == now + timedelta(days=1)
    assert timestamp.utcoffset() == timedelta(0)


def test_duplicate_codes_leave_records_intact(client, roles, event):
    create(client, roles, event)
    second = create(client, roles, event | {"event_code": "SECOND"})
    before = listing(client, roles)
    assert client.post(EVENTS, headers=roles["admin"], json=event).status_code == 409
    assert client.put(f"{EVENTS}/{second['id']}", headers=roles["admin"], json=event).status_code == 409
    assert listing(client, roles) == before


@pytest.mark.parametrize("field,value", [
    ("event_code", ""), ("name", " "), ("venue", ""), ("category", ""),
    ("event_datetime", "invalid"), ("ticket_price", -1), ("ticket_price", 1.5),
    ("seats_available", -1), ("seats_available", 2.5),
])
def test_invalid_event_writes_are_rejected(client, roles, event, field, value):
    invalid = event | {field: value}
    assert client.post(EVENTS, headers=roles["admin"], json=invalid).status_code == 422
    assert listing(client, roles) == []
    row = create(client, roles, event)
    before = listing(client, roles)
    assert client.put(f"{EVENTS}/{row['id']}", headers=roles["admin"], json=invalid).status_code == 422
    assert listing(client, roles) == before


def test_missing_events(client, roles, event):
    row = create(client, roles, event)
    missing = f"{EVENTS}/{row['id'] + 1}"
    for method, url, body in [("PUT", missing, event), ("DELETE", missing, None),
                              ("POST", missing + "/add-seats", {"seats": 1})]:
        assert client.request(method, url, json=body, headers=roles["admin"]).status_code == 404


def test_seat_additions(client, roles, event):
    row = create(client, roles, event)
    url = f"{EVENTS}/{row['id']}/add-seats"
    for invalid in [0, -1, 1.5, True, "2"]:
        assert client.post(url, headers=roles["admin"], json={"seats": invalid}).status_code == 422
    assert listing(client, roles)[0]["seats_available"] == 4
    barrier = Barrier(4)

    def add_seats(_):
        barrier.wait(timeout=10)
        return client.post(url, headers=roles["admin"], json={"seats": 2}).status_code

    with ThreadPoolExecutor(max_workers=4) as workers:
        assert list(workers.map(add_seats, range(4))) == [200] * 4
    assert listing(client, roles)[0]["seats_available"] == 12


@pytest.mark.parametrize("method,path", [
    ("GET", ""), ("POST", ""), ("PUT", "/1"), ("DELETE", "/1"), ("POST", "/1/add-seats"),
])
def test_event_permissions(client, roles, event, method, path):
    body = {"seats": 1} if path.endswith("add-seats") else event
    if method in ("GET", "DELETE"):
        body = None
    assert client.request(method, EVENTS + path, json=body).status_code == 401
    if method != "GET":
        response = client.request(method, EVENTS + path, json=body, headers=roles["user"])
        assert response.status_code == 403
