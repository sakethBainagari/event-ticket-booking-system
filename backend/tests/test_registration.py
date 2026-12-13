import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.passwords import verify_password


@pytest.mark.parametrize("length,status", [(7, 422), (8, 201)])
def test_minimum_password_length(client, account, length, status):
    response = client.post("/api/auth/register", json=account | {"password": "x" * length})
    assert response.status_code == status


def test_registration(client, account, auth_engine):
    response = client.post("/api/auth/register", json=account)
    assert response.status_code == 201
    data = response.json()
    assert data == dict(id=data["id"], name="Asha", email="asha@example.com", role="user")
    with Session(auth_engine) as session:
        user = session.get(User, data["id"])
        assert verify_password(account["password"], user.password_hash)
    duplicate = client.post("/api/auth/register", json=account | {"email": " ASHA@example.com "})
    assert duplicate.status_code == 409


@pytest.mark.parametrize("change", [
    {"email": "invalid"}, {"email": ""}, {"name": "  "}, {"password": ""},
    {"password": "short"}, {"password": " " * 16}, {"password": "x" * 129}, {"role": "admin"},
])
def test_registration_rejects_invalid_input(client, account, change, auth_engine):
    payload = account | change
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 422
    if payload["password"].strip():
        assert payload["password"] not in response.text
    with Session(auth_engine) as session:
        assert session.scalar(select(User.id)) is None
