import secrets

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.passwords import verify_password


def run_cli(monkeypatch, name, email, password):
    answers = iter([name, email])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr("getpass.getpass", lambda prompt: password)
    from app.create_admin import main

    return main()


def test_cli_creates_admin_with_supplied_credentials(auth_engine, monkeypatch):
    email = f"{secrets.token_hex(8)}@example.com"
    password = secrets.token_urlsafe(24)
    assert run_cli(monkeypatch, "Operator", email, password) == 0
    with Session(auth_engine) as session:
        user = session.scalars(select(User)).one()
        assert (user.name, user.email, user.role) == ("Operator", email, "admin")
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(password, user.password_hash)


def test_duplicate_email_preserves_existing_account(client, account, auth_engine, monkeypatch):
    assert client.post("/api/auth/register", json=account).status_code == 201
    assert run_cli(monkeypatch, "Operator", account["email"].upper(), secrets.token_urlsafe(24)) != 0
    with Session(auth_engine) as session:
        user = session.scalars(select(User)).one()
        assert user.role == "user"
        assert verify_password(account["password"], user.password_hash)


@pytest.mark.parametrize("name,email,password", [
    (" ", "admin@example.com", None),
    ("Operator", "invalid", None),
    ("Operator", "admin@example.com", "short"),
    ("", "", ""),
])
def test_invalid_input_creates_no_admin(auth_engine, monkeypatch, name, email, password):
    if password is None:
        password = secrets.token_urlsafe(24)
    assert run_cli(monkeypatch, name, email, password) != 0
    with Session(auth_engine) as session:
        assert session.scalar(select(User.id)) is None
