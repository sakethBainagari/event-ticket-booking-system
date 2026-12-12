import os
from datetime import datetime, timezone

import jwt


def test_login_issues_expiring_signed_token(client, account):
    user = client.post("/api/auth/register", json=account).json()
    response = client.post("/api/auth/login", json={
        "email": " ASHA@EXAMPLE.COM ", "password": account["password"],
    })
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    claims = jwt.decode(data["access_token"], os.environ["JWT_SECRET"], algorithms=["HS256"])
    assert claims["sub"] == str(user["id"])
    assert 0 < claims["exp"] - datetime.now(timezone.utc).timestamp() <= 1800


def test_invalid_credentials_return_same_error(client, account):
    client.post("/api/auth/register", json=account)
    for email in (account["email"], "unknown@example.com"):
        response = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid email or password"}
