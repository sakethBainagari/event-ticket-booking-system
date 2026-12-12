from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db_session
from app.models import User
from app.passwords import hash_password

router = APIRouter(prefix="/api/auth")
Database = Annotated[Session, Depends(get_db_session)]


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
