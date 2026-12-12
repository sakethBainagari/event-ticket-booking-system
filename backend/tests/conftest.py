import secrets

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.models import User


@pytest.fixture
def auth_engine(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path.as_posix()}/auth.db")
    monkeypatch.setenv("JWT_SECRET", secrets.token_urlsafe(32))
    engine = database.create_db_engine()
    monkeypatch.setattr(database, "engine", engine)
    User.__table__.create(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(auth_engine):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def account():
    return dict(name="Asha", email="Asha@example.com", password="only for this test")
