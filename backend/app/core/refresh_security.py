import secrets
import hashlib
import uuid

from datetime import datetime, timedelta, timezone


REFRESH_TOKEN_EXPIRE_DAYS = 7


def generate_refresh_token() -> str:

    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def generate_session_id() -> str:

    return str(uuid.uuid4())


def get_refresh_token_expiry() -> datetime:

    return datetime.now(timezone.utc) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )