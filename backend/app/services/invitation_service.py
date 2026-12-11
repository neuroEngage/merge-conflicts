from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.organization import Organization
from app.models.invitation import Invitation

from app.schemas.invitation import InvitationCreate

from app.core.invitation_security import (
    generate_invitation_token,
    hash_invitation_token,
    get_invitation_expiry
)


# CREATE INVITATION

def create_invitation(
    organization_id: int,
    request: InvitationCreate,
    invited_by: int,
    db: Session
):

    email = request.email.lower()

    organization = db.scalar(
        select(Organization)
        .where(Organization.id == organization_id)
        .with_for_update()
    )

    if organization is None or not organization.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active organization not found"
        )

    role = db.get(Role, request.role_id)

    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )

    if role.name not in ("analyst", "viewer"):
        raise HTTPException(
            status_code=403,
            detail="This role cannot be assigned through invitations"
        )

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user is not None:

        if not existing_user.is_active:
            raise HTTPException(
                status_code=409,
                detail="User account is inactive"
            )

        membership = db.scalar(
            select(UserRole.user_id)
            .where(
                UserRole.user_id == existing_user.id,
                UserRole.organization_id == organization_id
            )
            .limit(1)
        )

        if membership is not None:
            raise HTTPException(
                status_code=409,
                detail="User is already an organization member"
            )

    existing_invitation = db.scalar(
        select(Invitation)
        .where(
            Invitation.organization_id == organization_id,
            Invitation.email == email,
            Invitation.status == "pending",
            Invitation.expires_at > datetime.now(timezone.utc)
        )
        .limit(1)
    )

    if existing_invitation is not None:
        raise HTTPException(
            status_code=409,
            detail="An active invitation already exists"
        )

    token = generate_invitation_token()

    token_hash = hash_invitation_token(token)

    invitation = Invitation(
        organization_id=organization_id,
        email=email,
        role_id=request.role_id,
        invited_by=invited_by,
        token_hash=token_hash,
        status="pending",
        expires_at=get_invitation_expiry()
    )

    try:

        db.add(invitation)
        db.commit()
        db.refresh(invitation)

    except Exception:

        db.rollback()
        raise

    return {
        "id": invitation.id,
        "organization_id": invitation.organization_id,
        "email": invitation.email,
        "role_id": invitation.role_id,
        "status": invitation.status,
        "expires_at": invitation.expires_at,
        "invitation_token": token
    }


# ACCEPT INVITATION

def accept_invitation(
    token: str,
    current_user: User,
    db: Session
):

    token_hash = hash_invitation_token(token)

    organization_id = db.scalar(
        select(Invitation.organization_id)
        .where(Invitation.token_hash == token_hash)
    )

    if organization_id is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid invitation"
        )

    organization = db.scalar(
        select(Organization)
        .where(Organization.id == organization_id)
        .with_for_update()
    )

    if organization is None or not organization.is_active:
        raise HTTPException(
            status_code=403,
            detail="Organization is inactive"
        )

    invitation = db.scalar(
        select(Invitation)
        .where(Invitation.token_hash == token_hash)
        .with_for_update()
    )

    if invitation is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid invitation"
        )

    if invitation.email != current_user.email.lower():
        raise HTTPException(
            status_code=403,
            detail="Invitation email does not match your account"
        )

    if invitation.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Invitation is no longer available"
        )

    now = datetime.now(timezone.utc)

    if invitation.expires_at <= now:
        raise HTTPException(
            status_code=410,
            detail="Invitation has expired"
        )

    role = db.get(Role, invitation.role_id)

    if role is None or role.name not in ("analyst", "viewer"):
        raise HTTPException(
            status_code=403,
            detail="Invitation role is not permitted"
        )

    membership = db.scalar(
        select(UserRole.user_id)
        .where(
            UserRole.user_id == current_user.id,
            UserRole.organization_id == organization_id
        )
        .limit(1)
    )

    if membership is not None:
        raise HTTPException(
            status_code=409,
            detail="User is already an organization member"
        )

    assignment = UserRole(
        user_id=current_user.id,
        organization_id=organization_id,
        role_id=role.id
    )

    response = {
        "message": "Invitation accepted successfully",
        "organization_id": organization_id,
        "user_id": current_user.id,
        "role_id": role.id,
        "role_name": role.name
    }

    try:

        db.add(assignment)

        invitation.status = "accepted"
        invitation.accepted_at = now

        db.commit()

    except Exception:

        db.rollback()
        raise

    return response


# VIEW ORGANIZATION INVITATIONS

def get_organization_invitations(
    organization_id: int,
    db: Session
):

    query = (
        select(
            Invitation.id,
            Invitation.organization_id,
            Invitation.email,
            Invitation.role_id,
            Role.name.label("role_name"),
            Invitation.invited_by,
            Invitation.status,
            Invitation.created_at,
            Invitation.expires_at,
            Invitation.accepted_at
        )
        .join(
            Role,
            Invitation.role_id == Role.id
        )
        .where(
            Invitation.organization_id == organization_id
        )
        .order_by(Invitation.created_at.desc())
    )

    results = db.execute(query).all()

    invitations = []

    now = datetime.now(timezone.utc)

    for row in results:

        status = row.status

        if status == "pending" and row.expires_at <= now:

            status = "expired"

        invitations.append({
            "id": row.id,
            "organization_id": row.organization_id,
            "email": row.email,
            "role_id": row.role_id,
            "role_name": row.role_name,
            "invited_by": row.invited_by,
            "status": status,
            "created_at": row.created_at,
            "expires_at": row.expires_at,
            "accepted_at": row.accepted_at
        })

    return invitations


# CANCEL INVITATION

def cancel_invitation(
    organization_id: int,
    invitation_id: int,
    db: Session
):

    organization = db.scalar(
        select(Organization)
        .where(Organization.id == organization_id)
        .with_for_update()
    )

    if organization is None or not organization.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active organization not found"
        )

    invitation = db.scalar(
        select(Invitation)
        .where(
            Invitation.id == invitation_id,
            Invitation.organization_id == organization_id
        )
        .with_for_update()
    )

    if invitation is None:
        raise HTTPException(
            status_code=404,
            detail="Invitation not found"
        )

    if invitation.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending invitations can be cancelled"
        )

    if invitation.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=410,
            detail="Invitation has already expired"
        )

    try:

        invitation.status = "cancelled"

        db.commit()

    except Exception:

        db.rollback()
        raise

    return {
        "message": "Invitation cancelled successfully",
        "invitation_id": invitation_id,
        "organization_id": organization_id,
        "status": "cancelled"
    }