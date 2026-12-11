import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from fastapi import HTTPException

from app.models.user import User

from app.schemas.user import (
    UserRegister,
    UserLogin
)

from app.core.security import (
    hash_password,
    verify_password
)


# DUMMY HASH FOR TIMING ATTACK MITIGATION

DUMMY_PASSWORD_HASH = hash_password(
    secrets.token_urlsafe(32)
)


# REGISTER USER

def register_user(
    user: UserRegister,
    db: Session
):

    email = user.email.lower()

    existing_user = db.scalar(

        select(User)

        .where(User.email == email)
    )

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(

        full_name=user.full_name,

        email=email,

        password_hash=hash_password(
            user.password
        )
    )

    try:

        db.add(new_user)

        db.commit()

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Registration conflicts with an existing record"
        )

    db.refresh(new_user)

    return new_user


# LOGIN USER

def login_user(
    user: UserLogin,
    db: Session
):

    email = user.email.lower()

    existing_user = db.scalar(

        select(User)

        .where(User.email == email)
    )

    password_hash = (

        existing_user.password_hash

        if existing_user

        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        user.password,
        password_hash
    )

    if (
        existing_user is None
        or not password_valid
        or not existing_user.is_active
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return existing_user