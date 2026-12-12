import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import auth
from app.models import User
from app.tokens import issue_token


@pytest.mark.parametrize("role,status", [("admin", 200), ("user", 403), (None, 401)])
def test_admin_access(auth_engine, role, status):
    app = FastAPI()

    @app.get("/admin", dependencies=[Depends(auth.require_admin)])
    def admin_only():
        return {"allowed": True}

    headers = {}
    if role:
        with Session(auth_engine) as session:
            user = User(name="Tester", email="tester@example.com", password_hash="unused", role=role)
            session.add(user)
            session.commit()
            headers["Authorization"] = f"Bearer {issue_token(user.id)}"

    with TestClient(app) as client:
        assert client.get("/admin", headers=headers).status_code == status
