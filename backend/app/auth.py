import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db_session
from app.models import User
from app.passwords import hash_password, verify_password
from app.tokens import issue_token, token_user_id

router = APIRouter(prefix="/api/auth")
Database = Annotated[Session, Depends(get_db_session)]
_dummy_hash = hash_password(secrets.token_urlsafe(32))


def get_current_user(
    session: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> User:
    unauthorized = HTTPException(401, "Invalid authentication credentials", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        user_id = token_user_id(credentials.credentials)
    except (InvalidTokenError, TypeError, OverflowError) as error:
        raise unauthorized from error
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class Registration(Credentials):
    name: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name is required")
        return value.strip()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        if not password.strip() or not 15 <= len(password) <= 128:
            raise ValueError("Use a password of 15 to 128 characters")
        return value


class PublicUser(BaseModel):
    id: int
    email: str
    name: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: PublicUser


def create_user(data: Registration, session: Session, role: str = "user") -> User:
    user = User(name=data.name, email=data.email, role=role,
                password_hash=hash_password(data.password.get_secret_value()))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if "UNIQUE constraint failed: users.email" in str(error.orig):
            raise ValueError("Email already registered") from error
        raise
    return user


@router.post("/register", status_code=201, response_model=PublicUser)
def register(data: Registration, session: Database):
    try:
        return create_user(data, session)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.post("/login", response_model=LoginResponse)
def login(data: Credentials, session: Database):
    user = session.scalar(select(User).where(User.email == data.email))
    hashed = user.password_hash if user else _dummy_hash
    if not verify_password(data.password.get_secret_value(), hashed) or user is None:
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": issue_token(user.id), "token_type": "bearer", "user": user}
