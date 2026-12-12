import os
from datetime import datetime, timedelta, timezone

import jwt


def signing_key() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret.encode()) < 32:
        raise RuntimeError("Configure JWT_SECRET with at least 32 random bytes")
    return secret


def issue_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode({"sub": str(user_id), "exp": expires}, signing_key(), algorithm="HS256")
