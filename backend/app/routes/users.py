import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal

from app.models.user import User

from app.core.permissions import require_permission

from app.schemas.organization import (
    OrganizationMemberResponse,
    RoleResponse,
    RoleAssignmentRequest,
    RoleAssignmentResponse,
    RoleRemovalResponse,
    MemberRemovalResponse
)

from app.services.user_service import (
    get_organization_users,
    get_available_roles,
    assign_role,
    remove_role,
    remove_organization_member
)

from app.services.audit_service import create_audit_log


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}",
    tags=["User Management"]
)


logger = logging.getLogger(__name__)


# WRITE USER MANAGEMENT AUDIT LOG

def write_user_audit(
    action: str,
    actor_user_id: int,
    organization_id: int,
    target_user_id: int,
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

                resource_type="user",

                resource_id=target_user_id,

                request=request,

                details=details
            )

            audit_db.commit()

    except Exception:

        logger.error(
            "User management audit write failed: %s",
            action
        )


# GET ORGANIZATION USERS

@router.get(
    "/users",
    response_model=list[OrganizationMemberResponse]
)
def get_users(
    organization_id: int,

    current_user: User = Depends(
        require_permission("user:manage")
    ),

    db: Session = Depends(get_db)
):

    return get_organization_users(
        organization_id=organization_id,
        db=db
    )


# GET AVAILABLE ROLES

@router.get(
    "/roles",
    response_model=list[RoleResponse]
)
def get_roles(
    organization_id: int,

    current_user: User = Depends(
        require_permission("role:assign")
    ),

    db: Session = Depends(get_db)
):

    return get_available_roles(db)


# ASSIGN ROLE

@router.post(
    "/users/{user_id}/roles",
    response_model=RoleAssignmentResponse,
    status_code=201
)
def assign_user_role(
    organization_id: int,

    user_id: int,

    role_request: RoleAssignmentRequest,

    request: Request,

    current_user: User = Depends(
        require_permission("role:assign")
    ),

    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = assign_role(

        organization_id=organization_id,

        user_id=user_id,

        role_id=role_request.role_id,

        db=db
    )

    write_user_audit(

        action="rbac.role_assign",

        actor_user_id=actor_user_id,

        organization_id=organization_id,

        target_user_id=user_id,

        request=request,

        details={

            "target_user_id": user_id,

            "role_id": result["role_id"],

            "role_name": result["role_name"]
        }
    )

    return result


# REMOVE ROLE

@router.delete(
    "/users/{user_id}/roles/{role_id}",
    response_model=RoleRemovalResponse
)
def remove_user_role(
    organization_id: int,

    user_id: int,

    role_id: int,

    request: Request,

    current_user: User = Depends(
        require_permission("role:assign")
    ),

    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = remove_role(

        organization_id=organization_id,

        user_id=user_id,

        role_id=role_id,

        db=db
    )

    write_user_audit(

        action="rbac.role_remove",

        actor_user_id=actor_user_id,

        organization_id=organization_id,

        target_user_id=user_id,

        request=request,

        details={

            "target_user_id": user_id,

            "role_id": result["role_id"],

            "role_name": result["role_name"]
        }
    )

    return result


# REMOVE ORGANIZATION MEMBER

@router.delete(
    "/users/{user_id}",
    response_model=MemberRemovalResponse,

    dependencies=[
        Depends(
            require_permission("role:assign")
        )
    ]
)
def remove_member(
    organization_id: int,

    user_id: int,

    request: Request,

    current_user: User = Depends(
        require_permission("user:manage")
    ),

    db: Session = Depends(get_db)
):

    actor_user_id = current_user.id

    result = remove_organization_member(

        organization_id=organization_id,

        user_id=user_id,

        removed_by=actor_user_id,

        db=db
    )

    write_user_audit(

        action="organization.member_remove",

        actor_user_id=actor_user_id,

        organization_id=organization_id,

        target_user_id=user_id,

        request=request,

        details={

            "target_user_id": user_id,

            "removed_roles": result["removed_roles"]
        }
    )

    return result