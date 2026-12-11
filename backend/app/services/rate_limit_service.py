import math

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.login_attempt import LoginAttempt


MAX_FAILED_ATTEMPTS = 5

ATTEMPT_WINDOW_MINUTES = 15

BLOCK_DURATION_MINUTES = 15


# CHECK LOGIN RATE LIMIT

def check_login_rate_limit(
    email: str,
    ip_address: str,
    db: Session
):

    email = email.lower()

    # Create record if it does not exist

    statement = (
        insert(LoginAttempt)
        .values(
            email=email,
            ip_address=ip_address,
            failed_attempts=0,
            first_attempt_at=datetime.now(timezone.utc)
        )
        .on_conflict_do_nothing(
            index_elements=["email", "ip_address"]
        )
    )

    db.execute(statement)

    # Lock the record during login verification

    attempt = db.scalar(

        select(LoginAttempt)

        .where(
            LoginAttempt.email == email,
            LoginAttempt.ip_address == ip_address
        )

        .with_for_update()

        .execution_options(populate_existing=True)
    )

    now = datetime.now(timezone.utc)

    # Check whether login is currently blocked

    if attempt.blocked_until is not None:

        if attempt.blocked_until > now:

            retry_after = math.ceil(
                (attempt.blocked_until - now).total_seconds()
            )

            raise HTTPException(
                status_code=429,
                detail="Too many login attempts. Try again later.",
                headers={
                    "Retry-After": str(retry_after)
                }
            )

        # Reset after block expires

        attempt.failed_attempts = 0

        attempt.first_attempt_at = now

        attempt.blocked_until = None

    # Reset if attempt window has expired

    elif now >= attempt.first_attempt_at + timedelta(
        minutes=ATTEMPT_WINDOW_MINUTES
    ):

        attempt.failed_attempts = 0

        attempt.first_attempt_at = now

    return attempt


# RECORD FAILED LOGIN

def record_failed_login(
    attempt: LoginAttempt,
    db: Session
):

    now = datetime.now(timezone.utc)

    if attempt.failed_attempts == 0:

        attempt.first_attempt_at = now

    attempt.failed_attempts += 1

    if attempt.failed_attempts >= MAX_FAILED_ATTEMPTS:

        attempt.blocked_until = now + timedelta(
            minutes=BLOCK_DURATION_MINUTES
        )

    db.commit()


# RESET AFTER SUCCESSFUL LOGIN

def reset_login_attempts(
    attempt: LoginAttempt
):

    attempt.failed_attempts = 0

    attempt.first_attempt_at = datetime.now(timezone.utc)

    attempt.blocked_until = None