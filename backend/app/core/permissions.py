import logging

from fastapi import Depends, HTTPException, Request

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal

from app.models.user import User
from app.models.organization import Organization
from app.models.permission import Permission
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission

from app.core.dependencies import get_current_user

from app.services.audit_service import create_audit_log


logger = logging.getLogger(__name__)


# RECORD PERMISSION DENIED EVENT

def log_permission_denied(
    user_id: int,
    organization_id: int,
    permission_name: str,
    request: Request
):

    try:

        with SessionLocal() as audit_db:

            create_audit_log(

                db=audit_db,

                actor_user_id=user_id,

                organization_id=organization_id,

                action="rbac.permission_denied",

                status="denied",

                resource_type="permission",

                request=request,

                details={
                    "permission": permission_name,
                    "reason": "insufficient_permissions"
                }
            )

            audit_db.commit()

    except Exception:

        logger.error(
            "Permission denied audit write failed"
        )


# CHECK REQUIRED PERMISSION

def require_permission(permission_name: str):

    def check_permission(

        organization_id: int,

        request: Request,

        current_user: User = Depends(
            get_current_user
        ),

        db: Session = Depends(get_db)

    ):

        permission_id = db.scalar(

            select(Permission.id)

            .select_from(UserRole)

            .join(
                Organization,
                Organization.id ==
                UserRole.organization_id
            )

            .join(
                RolePermission,
                RolePermission.role_id ==
                UserRole.role_id
            )

            .join(
                Permission,
                Permission.id ==
                RolePermission.permission_id
            )

            .where(

                UserRole.user_id ==
                current_user.id,

                UserRole.organization_id ==
                organization_id,

                Organization.is_active.is_(True),

                Permission.name ==
                permission_name
            )

            .limit(1)
        )

        if permission_id is None:

            user_id = current_user.id

            # Confirm membership before exposing
            # the actor in organization-level logs.

            membership = db.scalar(

                select(UserRole.user_id)

                .where(

                    UserRole.user_id == user_id,

                    UserRole.organization_id ==
                    organization_id
                )

                .limit(1)
            )

            # Use global audit scope for non-members.

            audit_organization_id = (
                organization_id
                if membership is not None
                else None
            )

            db.rollback()

            log_permission_denied(

                user_id=user_id,

                organization_id=audit_organization_id,

                permission_name=permission_name,

                request=request
            )

            raise HTTPException(

                status_code=403,

                detail=(
                    "You do not have "
                    "the required permission"
                )
            )

        return current_user

    return check_permission