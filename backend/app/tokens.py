import os
import re
from datetime import datetime, timedelta, timezone

import jwt

SIGNING_ALGORITHM = "HS256"


def signing_key() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret.encode()) < 32:
        raise RuntimeError("Configure JWT_SECRET with at least 32 random bytes")
    return secret


def issue_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode({"sub": str(user_id), "exp": expires}, signing_key(), algorithm=SIGNING_ALGORITHM)


def token_user_id(token: str) -> int:
    claims = jwt.decode(
        token, signing_key(), algorithms=[SIGNING_ALGORITHM], options={"require": ["sub", "exp"]}
    )
    subject = claims["sub"]
    if not isinstance(subject, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", subject):
        raise jwt.InvalidTokenError("Invalid user ID")
    user_id = int(subject)
    if user_id > 2**63 - 1:
        raise jwt.InvalidTokenError("User ID exceeds SQLite integer range")
    return user_id
