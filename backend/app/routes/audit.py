from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Response
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User

from app.core.permissions import require_permission

from app.schemas.audit import AuditLogListResponse

from app.services.audit_service import (
    get_organization_audit_logs
)


router = APIRouter(

    prefix="/api/v1/organizations/{organization_id}",

    tags=["Audit Logs"]
)


@router.get(
    "/audit-logs",
    response_model=AuditLogListResponse
)
def get_audit_logs(

    organization_id: int,

    response: Response,

    action: str | None = Query(
        default=None,
        max_length=100
    ),

    status: Literal[
        "success",
        "failure",
        "denied"
    ] | None = None,

    actor_user_id: int | None = Query(
        default=None,
        gt=0
    ),

    limit: int = Query(
        default=20,
        ge=1,
        le=100
    ),

    offset: int = Query(
        default=0,
        ge=0
    ),

    current_user: User = Depends(
        require_permission("audit:view")
    ),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = "no-store"

    return get_organization_audit_logs(

        organization_id=organization_id,

        db=db,

        action=action,

        status=status,

        actor_user_id=actor_user_id,

        limit=limit,

        offset=offset
    )