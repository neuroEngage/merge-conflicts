from datetime import datetime, timezone
from uuid import UUID

from fastapi import Depends, HTTPException

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from jwt.exceptions import InvalidTokenError

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.core.security import decode_access_token


bearer_scheme = HTTPBearer(
    auto_error=False
)


def get_current_user(

    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),

    db: Session = Depends(get_db)

):

    credentials_error = HTTPException(

        status_code=401,

        detail="Invalid, expired or revoked access token",

        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    # CHECK TOKEN PRESENCE

    if credentials is None:

        raise credentials_error

    # VALIDATE JWT

    try:

        payload = decode_access_token(
            credentials.credentials
        )

        user_id = int(payload["sub"])

        session_id = str(
            UUID(payload["sid"])
        )

        if user_id <= 0:

            raise credentials_error

    except (
        InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError
    ):

        raise credentials_error

    # CHECK USER ACCOUNT

    user = db.get(
        User,
        user_id
    )

    if user is None or not user.is_active:

        raise credentials_error

    # CHECK LOGIN SESSION

    active_session = db.scalar(

        select(RefreshToken.id)

        .where(

            RefreshToken.user_id == user_id,

            RefreshToken.session_id == session_id,

            RefreshToken.revoked_at.is_(None),

            RefreshToken.expires_at >
            datetime.now(timezone.utc)

        )

        .limit(1)
    )

    if active_session is None:

        raise credentials_error

    return user