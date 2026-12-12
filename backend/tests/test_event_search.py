from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.models import Event, User
from app.tokens import issue_token

SEARCH = "/api/events/search"


@pytest.fixture
def midnight():
    future = datetime.now(timezone.utc) + timedelta(days=7)
    return future.replace(hour=0, minute=0, second=0, microsecond=0)


@pytest.fixture
def headers(auth_engine, midnight):
    Event.__table__.create(auth_engine)
    with Session(auth_engine) as session:
        user = User(name="Listener", email="listener@example.org", password_hash="unused")
        session.add(user)
        for code, name, venue, category, seconds, price in [
            ("NEXT", "Jazz Encore", "City Hall", "Music", 86400, 2001),
            ("TIE1", "Jazz Night", "West Hall", "Music", 0, 2000),
            ("TIE2", "Jazz Talks", "West Hall", "Music Talks", 0, 2000),
            ("EARLY", "Chef's Table", "West Kitchen", "Food", -1, 1999),
            ("LATE", "West Side", "Studio", "Theatre", 86399, 0),
            ("PAST", "Jazz Night", "West Hall", "Music", -864000, 2000),
        ]:
            session.add(Event(event_code=code, name=name, venue=venue, category=category,
                              event_datetime=midnight + timedelta(seconds=seconds),
                              ticket_price=price, seats_available=10))
        session.commit()
        return {"Authorization": f"Bearer {issue_token(user.id)}"}


def matches(client, headers, params):
    response = client.get(SEARCH, headers=headers, params=params)
    assert response.status_code == 200, response.text
    return [row["event_code"] for row in response.json()]


@pytest.mark.parametrize("params,expected", [
    ({}, ["EARLY", "TIE1", "TIE2", "LATE", "NEXT"]),
    ({"name": "aZz"}, ["TIE1", "TIE2", "NEXT"]),
    ({"venue": "sT hA"}, ["TIE1", "TIE2"]),
    ({"category": "mUsIc"}, ["TIE1", "NEXT"]),
    ({"min_price": 2001}, ["NEXT"]),
    ({"max_price": 0}, ["LATE"]),
    ({"min_price": 2000, "max_price": 2000}, ["TIE1", "TIE2"]),
    ({"name": "f's"}, ["EARLY"]),
    ({"venue": "absent"}, []),
])
def test_search_filters(client, headers, params, expected):
    assert matches(client, headers, params) == expected


def test_utc_date_boundaries(client, headers, midnight):
    day = midnight.date().isoformat()
    assert matches(client, headers, {"start_date": day}) == ["TIE1", "TIE2", "LATE", "NEXT"]
    assert matches(client, headers, {"end_date": day}) == ["EARLY", "TIE1", "TIE2", "LATE"]
    assert matches(client, headers, {"start_date": day, "end_date": day}) == ["TIE1", "TIE2", "LATE"]


def test_combined_search(client, headers, midnight):
    day = midnight.date().isoformat()
    params = dict(name="jazz", venue="hall", category="Music", start_date=day, end_date=day,
                  min_price=2000, max_price=2000)
    assert matches(client, headers, params) == ["TIE1"]


@pytest.mark.parametrize("params", [
    {"min_price": -1}, {"max_price": -1}, {"min_price": 2, "max_price": 1},
    {"min_price": "free"}, {"max_price": "1.5"}, {"start_date": "invalid"},
    {"end_date": "2030-02-30"}, {"start_date": "2030-03-02", "end_date": "2030-03-01"},
])
def test_invalid_search(client, headers, params):
    response = client.get(SEARCH, headers=headers, params=params)
    assert response.status_code == 422, response.text


def test_search_requires_authentication(client):
    assert client.get(SEARCH).status_code == 401


def test_literal_wildcards(client, headers, auth_engine, midnight):
    with Session(auth_engine) as session:
        session.add(Event(event_code="SPECIAL", name="100% Live", venue="Hall_A/B",
                          category="Music", event_datetime=midnight, ticket_price=0, seats_available=1))
        session.commit()
    assert matches(client, headers, {"name": "%"}) == ["SPECIAL"]
    assert matches(client, headers, {"venue": "_a/"}) == ["SPECIAL"]
