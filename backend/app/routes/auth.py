import logging

from fastapi import (
    APIRouter,
    Depends,
    Response,
    Request,
    HTTPException
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal

from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.schemas.user import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    LogoutResponse
)

from app.services.auth_service import (
    register_user,
    login_user
)

from app.services.refresh_service import (
    create_login_session,
    rotate_refresh_token,
    logout_session,
    logout_all_sessions
)

from app.services.rate_limit_service import (
    check_login_rate_limit,
    record_failed_login,
    reset_login_attempts
)

from app.services.audit_service import (
    create_audit_log
)

from app.core.dependencies import (
    get_current_user
)

from app.core.refresh_security import (
    hash_refresh_token
)

from app.core.cookie_security import (
    COOKIE_NAME,
    verify_request_origin,
    set_refresh_cookie,
    get_refresh_cookie,
    delete_refresh_cookie
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

logger = logging.getLogger(__name__)


# SAVE AUTHENTICATION AUDIT EVENT

def write_auth_audit(
    action: str,
    status: str,
    request: Request,
    actor_user_id: int | None = None,
    details: dict | None = None
):

    try:

        with SessionLocal() as audit_db:

            create_audit_log(

                db=audit_db,

                action=action,

                status=status,

                actor_user_id=actor_user_id,

                resource_type="authentication",

                request=request,

                details=details
            )

            audit_db.commit()

    except Exception:

        logger.error(
            "Authentication audit write failed: %s",
            action
        )


# IDENTIFY REFRESH TOKEN OWNER

def get_token_owner(
    token: str,
    db: Session
):

    return db.scalar(

        select(RefreshToken.user_id)

        .where(
            RefreshToken.token_hash ==
            hash_refresh_token(token)
        )
    )


# REGISTER API

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    user: UserRegister,
    request: Request,
    db: Session = Depends(get_db)
):

    new_user = register_user(user, db)

    write_auth_audit(

        action="auth.register",

        status="success",

        request=request,

        actor_user_id=new_user.id
    )

    return new_user


# LOGIN API

@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=200
)
def login(
    user: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    verify_request_origin(request)

    email = user.email.lower()

    ip_address = (
        request.client.host
        if request.client
        else "unknown"
    )

    try:

        attempt = check_login_rate_limit(

            email=email,

            ip_address=ip_address,

            db=db
        )

        try:

            authenticated_user = login_user(
                user,
                db
            )

        except HTTPException as exc:

            if exc.status_code == 401:

                record_failed_login(
                    attempt=attempt,
                    db=db
                )

            raise

        reset_login_attempts(attempt)

        user_id = authenticated_user.id

        tokens = create_login_session(
            user_id=user_id,
            db=db
        )

    except HTTPException as exc:

        db.rollback()

        if exc.status_code == 401:

            write_auth_audit(

                action="auth.login",

                status="failure",

                request=request,

                details={
                    "attempted_email": email,
                    "reason": "invalid_credentials"
                }
            )

        elif exc.status_code == 429:

            write_auth_audit(

                action="auth.rate_limit",

                status="denied",

                request=request,

                details={
                    "attempted_email": email,
                    "reason": "login_limit_exceeded"
                }
            )

        raise

    except Exception:

        db.rollback()

        raise

    set_refresh_cookie(

        response=response,

        refresh_token=tokens["refresh_token"]
    )

    write_auth_audit(

        action="auth.login",

        status="success",

        request=request,

        actor_user_id=user_id
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return {

        "access_token": tokens["access_token"],

        "token_type": "bearer"
    }


# REFRESH TOKEN API

@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=200
)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    verify_request_origin(request)

    user_id = None

    try:

        refresh_token = get_refresh_cookie(
            request
        )

        user_id = get_token_owner(
            refresh_token,
            db
        )

        tokens = rotate_refresh_token(

            token=refresh_token,

            db=db
        )

    except HTTPException as exc:

        db.rollback()

        if exc.status_code == 401:

            write_auth_audit(

                action="auth.refresh",

                status="failure",

                request=request,

                actor_user_id=user_id,

                details={
                    "reason": "refresh_token_rejected"
                }
            )

        raise

    except Exception:

        db.rollback()

        raise

    set_refresh_cookie(

        response=response,

        refresh_token=tokens["refresh_token"]
    )

    write_auth_audit(

        action="auth.refresh",

        status="success",

        request=request,

        actor_user_id=user_id
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return {

        "access_token": tokens["access_token"],

        "token_type": "bearer"
    }


# LOGOUT API

@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=200
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    verify_request_origin(request)

    refresh_token = request.cookies.get(
        COOKIE_NAME
    )

    user_id = None

    if refresh_token and len(refresh_token) == 43:

        user_id = get_token_owner(
            refresh_token,
            db
        )

        logout_session(

            token=refresh_token,

            db=db
        )

    delete_refresh_cookie(response)

    write_auth_audit(

        action="auth.logout",

        status="success",

        request=request,

        actor_user_id=user_id,

        details={
            "reason": "logout_request_completed"
        }
    )

    response.headers["Cache-Control"] = "no-store"

    return {

        "message": "Logout successful"
    }


# LOGOUT FROM ALL DEVICES

@router.post(
    "/logout-all",
    response_model=LogoutResponse,
    status_code=200
)
def logout_all(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    verify_request_origin(request)

    user_id = current_user.id

    result = logout_all_sessions(

        user_id=user_id,

        db=db
    )

    delete_refresh_cookie(response)

    write_auth_audit(

        action="auth.logout_all",

        status="success",

        request=request,

        actor_user_id=user_id
    )

    response.headers["Cache-Control"] = "no-store"

    return result


# GET CURRENT USER API

@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):

    return current_user