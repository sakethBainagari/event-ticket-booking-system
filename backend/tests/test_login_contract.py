import os

import jwt
import pytest
from sqlalchemy.orm import Session

from app.models import User


@pytest.mark.parametrize("role", ["user", "admin"])
def test_login_returns_only_public_identity_and_bearer_token(client, account, auth_engine, role):
    registered = client.post("/api/auth/register", json=account)
    assert registered.status_code == 201
    identity = registered.json()
    with Session(auth_engine) as session:
        user = session.get(User, identity["id"])
        user.role = role
        session.commit()
        password_hash = user.password_hash

    credentials = {"email": account["email"], "password": account["password"]}
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    claims = jwt.decode(payload["access_token"], os.environ["JWT_SECRET"], algorithms=["HS256"])
    assert claims["sub"] == str(identity["id"])
    assert password_hash not in response.text
    assert account["password"] not in response.text
    assert set(payload) == {"access_token", "token_type", "user"}
    assert payload["user"] == {
        "id": identity["id"], "name": account["name"], "email": account["email"].lower(), "role": role,
    }
