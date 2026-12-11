import logging

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.user import User

from app.core.dependencies import get_current_user

from app.core.cookie_security import (
    verify_request_origin,
    delete_refresh_cookie
)

from app.schemas.account import (
    AccountDeactivationRequest,
    AccountDeactivationResponse
)

from app.services.account_service import deactivate_account
from app.services.audit_service import create_audit_log


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

logger = logging.getLogger(__name__)


# ACCOUNT DEACTIVATION

@router.post(
    "/deactivate",
    response_model=AccountDeactivationResponse,
    status_code=200
)
def deactivate(
    account: AccountDeactivationRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    verify_request_origin(request)

    actor_user_id = current_user.id

    result = deactivate_account(
        user_id=actor_user_id,
        password=account.password,
        db=db
    )

    # RECORD AUDIT EVENT

    try:

        with SessionLocal() as audit_db:

            create_audit_log(
                db=audit_db,
                action="auth.deactivate",
                status="success",
                actor_user_id=actor_user_id,
                resource_type="user",
                resource_id=actor_user_id,
                request=request,
                details={
                    "reason": "self_account_deactivation"
                }
            )

            audit_db.commit()

    except Exception:

        logger.error(
            "Account deactivation audit write failed"
        )

    # REMOVE REFRESH COOKIE

    delete_refresh_cookie(response)

    response.headers["Cache-Control"] = "no-store"

    return result