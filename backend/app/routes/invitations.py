import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.user import User

from app.core.dependencies import get_current_user
from app.core.permissions import require_permission

from app.schemas.invitation import (
    InvitationCreate,
    InvitationResponse,
    InvitationAccept,
    InvitationAcceptResponse,
    InvitationListResponse,
    InvitationCancelResponse
)

from app.services.invitation_service import (
    create_invitation,
    accept_invitation,
    get_organization_invitations,
    cancel_invitation
)

from app.services.audit_service import create_audit_log


router = APIRouter(
    prefix="/api/v1",
    tags=["Invitations"]
)

logger = logging.getLogger(__name__)


# WRITE INVITATION AUDIT LOG

def write_invitation_audit(
    action: str,
    actor_user_id: int,
    organization_id: int,
    request: Request,
    details: dict | None = None
):

    try:

        with SessionLocal() as audit_db:

            create_audit_log(
                db=audit_db,
                action=action,
                status="success",
                actor_user_id=actor_user_id,
                organization_id=organization_id,
                resource_type="invitation",
                request=request,
                details=details
            )

            audit_db.commit()

    except Exception:

        logger.error(
            "Invitation audit write failed: %s",
            action
        )


# CREATE INVITATION

@router.post(
    "/organizations/{organization_id}/invitations",
    response_model=InvitationResponse,
    status_code=201,
    dependencies=[
        Depends(
            require_permission("role:assign")
        )
    ]
)
def invite_user(
    organization_id: int,
    invitation: InvitationCreate,
    request: Request,
    current_user: User = Depends(
        require_permission("user:manage")
    ),
    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = create_invitation(
        organization_id,
        invitation,
        actor_user_id,
        db
    )

    write_invitation_audit(
        action="invitation.create",
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        request=request,
        details={
            "role_id": invitation.role_id
        }
    )

    return result


# ACCEPT INVITATION

@router.post(
    "/invitations/accept",
    response_model=InvitationAcceptResponse
)
def accept(
    invitation: InvitationAccept,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = accept_invitation(
        invitation.invitation_token,
        current_user,
        db
    )

    write_invitation_audit(
        action="invitation.accept",
        actor_user_id=actor_user_id,
        organization_id=result["organization_id"],
        request=request,
        details={
            "role_id": result["role_id"],
            "role_name": result["role_name"]
        }
    )

    return result


# GET ORGANIZATION INVITATIONS

@router.get(
    "/organizations/{organization_id}/invitations",
    response_model=list[InvitationListResponse]
)
def get_invitations(
    organization_id: int,
    current_user: User = Depends(
        require_permission("user:manage")
    ),
    db: Session = Depends(get_db)
):

    return get_organization_invitations(
        organization_id,
        db
    )


# CANCEL INVITATION

@router.delete(
    "/organizations/{organization_id}/invitations/{invitation_id}",
    response_model=InvitationCancelResponse
)
def cancel(
    organization_id: int,
    invitation_id: int,
    request: Request,
    current_user: User = Depends(
        require_permission("user:manage")
    ),
    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = cancel_invitation(
        organization_id,
        invitation_id,
        db
    )

    write_invitation_audit(
        action="invitation.cancel",
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        request=request,
        details={
            "invitation_id": invitation_id
        }
    )

    return result