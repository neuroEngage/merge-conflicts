from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.core.security import create_access_token

from app.core.refresh_security import (
    generate_refresh_token,
    hash_refresh_token,
    generate_session_id,
    get_refresh_token_expiry
)


# LOCK USER

def lock_user(user_id: int, db: Session):

    return db.scalar(

        select(User)

        .where(User.id == user_id)

        .with_for_update()

        .execution_options(populate_existing=True)
    )


# REVOKE SESSION

def revoke_session(
    user_id: int,
    session_id: str,
    db: Session
):

    query = (

        update(RefreshToken)

        .where(

            RefreshToken.user_id == user_id,

            RefreshToken.session_id == session_id,

            RefreshToken.revoked_at.is_(None)
        )

        .values(
            revoked_at=datetime.now(timezone.utc)
        )
    )

    db.execute(query)


# CREATE LOGIN SESSION

def create_login_session(
    user_id: int,
    db: Session
):

    user = lock_user(user_id, db)

    if user is None or not user.is_active:

        raise HTTPException(
            status_code=401,
            detail="Invalid user account"
        )

    refresh_token = generate_refresh_token()

    session_id = generate_session_id()

    token_record = RefreshToken(

        user_id=user_id,

        session_id=session_id,

        token_hash=hash_refresh_token(
            refresh_token
        ),

        expires_at=get_refresh_token_expiry()
    )

    try:

        access_token = create_access_token(

            user_id=user_id,

            session_id=session_id
        )

        db.add(token_record)

        db.commit()

    except Exception:

        db.rollback()

        raise

    return {

        "access_token": access_token,

        "refresh_token": refresh_token,

        "token_type": "bearer"
    }


# ROTATE REFRESH TOKEN

def rotate_refresh_token(
    token: str,
    db: Session
):

    token_hash = hash_refresh_token(token)

    credentials_error = HTTPException(

        status_code=401,

        detail="Invalid or expired refresh token"
    )

    user_id = db.scalar(

        select(RefreshToken.user_id)

        .where(
            RefreshToken.token_hash == token_hash
        )
    )

    if user_id is None:

        raise credentials_error

    user = lock_user(user_id, db)

    if user is None:

        raise credentials_error

    existing_token = db.scalar(

        select(RefreshToken)

        .where(

            RefreshToken.token_hash == token_hash,

            RefreshToken.user_id == user_id
        )

        .with_for_update()

        .execution_options(populate_existing=True)
    )

    if existing_token is None:

        raise credentials_error

    now = datetime.now(timezone.utc)

    if not user.is_active:

        revoke_session(
            user_id,
            existing_token.session_id,
            db
        )

        db.commit()

        raise credentials_error

    if existing_token.expires_at <= now:

        raise credentials_error

    if existing_token.revoked_at is not None:

        revoke_session(
            user_id,
            existing_token.session_id,
            db
        )

        db.commit()

        raise credentials_error

    new_refresh_token = generate_refresh_token()

    new_token_record = RefreshToken(

        user_id=user_id,

        session_id=existing_token.session_id,

        token_hash=hash_refresh_token(
            new_refresh_token
        ),

        expires_at=existing_token.expires_at
    )

    try:

        db.add(new_token_record)

        db.flush()

        existing_token.revoked_at = now

        existing_token.replaced_by_id = (
            new_token_record.id
        )

        access_token = create_access_token(

            user_id=user_id,

            session_id=existing_token.session_id
        )

        db.commit()

    except Exception:

        db.rollback()

        raise

    return {

        "access_token": access_token,

        "refresh_token": new_refresh_token,

        "token_type": "bearer"
    }


# LOGOUT CURRENT SESSION

def logout_session(
    token: str,
    db: Session
):

    token_hash = hash_refresh_token(token)

    user_id = db.scalar(

        select(RefreshToken.user_id)

        .where(
            RefreshToken.token_hash == token_hash
        )
    )

    if user_id is None:

        return {
            "message": "Logout successful"
        }

    try:

        user = lock_user(user_id, db)

        if user is None:

            db.rollback()

            return {
                "message": "Logout successful"
            }

        existing_token = db.scalar(

            select(RefreshToken)

            .where(

                RefreshToken.token_hash == token_hash,

                RefreshToken.user_id == user_id
            )

            .with_for_update()

            .execution_options(populate_existing=True)
        )

        if existing_token is not None:

            revoke_session(

                user_id=user_id,

                session_id=existing_token.session_id,

                db=db
            )

        db.commit()

    except Exception:

        db.rollback()

        raise

    return {
        "message": "Logout successful"
    }


# LOGOUT FROM ALL DEVICES

def logout_all_sessions(
    user_id: int,
    db: Session
):

    try:

        user = lock_user(user_id, db)

        if user is None or not user.is_active:

            raise HTTPException(

                status_code=401,

                detail="Invalid user account"
            )

        query = (

            update(RefreshToken)

            .where(

                RefreshToken.user_id == user_id,

                RefreshToken.revoked_at.is_(None)
            )

            .values(
                revoked_at=datetime.now(timezone.utc)
            )
        )

        db.execute(query)

        db.commit()

    except Exception:

        db.rollback()

        raise

    return {
        "message": "Logged out from all devices"
    }