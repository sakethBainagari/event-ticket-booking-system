from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth
from app.models import User
from app.tokens import issue_token, signing_key


def request_current_user(headers):
    app = FastAPI()

    @app.get("/protected")
    def protected(user: User = Depends(auth.get_current_user)):
        return {"id": user.id, "email": user.email}

    with TestClient(app) as client:
        return client.get("/protected", headers=headers)


@pytest.fixture
def registered_user(client, account):
    response = client.post("/api/auth/register", json=account)
    assert response.status_code == 201
    return response.json()


def test_valid_token_returns_user(registered_user):
    token = issue_token(registered_user["id"])
    response = request_current_user({"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"id": registered_user["id"], "email": registered_user["email"]}


def test_missing_token_is_unauthorized(auth_engine):
    assert request_current_user({}).status_code == 401


@pytest.mark.parametrize("case", ["invalid", "expired", "modified", "nonexistent_user"])
def test_rejected_token_is_unauthorized(case, registered_user):
    user_id = registered_user["id"]
    if case == "invalid":
        token = "malformed"
    elif case == "expired":
        past = datetime.now(timezone.utc) - timedelta(minutes=1)
        token = jwt.encode({"sub": str(user_id), "exp": past}, signing_key(), algorithm="HS256")
    elif case == "modified":
        body, signature = issue_token(user_id).rsplit(".", 1)
        replacement = "A" if signature[0] != "A" else "B"
        token = f"{body}.{replacement}{signature[1:]}"
    else:
        token = issue_token(user_id + 1)

    assert request_current_user({"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("subject", ["invalid-id", str(2**63)])
def test_invalid_user_id_is_unauthorized(auth_engine, subject):
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    token = jwt.encode({"sub": subject, "exp": expires}, signing_key(), algorithm="HS256")
    assert request_current_user({"Authorization": f"Bearer {token}"}).status_code == 401
