from fastapi import HTTPException

from sqlalchemy import select, func, delete, update
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.organization import Organization
from app.models.invitation import Invitation


# GET ORGANIZATION USERS

def get_organization_users(
    organization_id: int,
    db: Session
):

    query = (
        select(
            User.id,
            User.full_name,
            User.email,
            User.is_active,
            Role.name.label("role")
        )
        .select_from(UserRole)
        .join(User, UserRole.user_id == User.id)
        .join(Role, UserRole.role_id == Role.id)
        .where(
            UserRole.organization_id == organization_id
        )
        .order_by(User.id, Role.name)
    )

    result = db.execute(query).all()

    users = {}

    for row in result:

        if row.id not in users:

            users[row.id] = {
                "id": row.id,
                "full_name": row.full_name,
                "email": row.email,
                "is_active": row.is_active,
                "roles": []
            }

        users[row.id]["roles"].append(row.role)

    return list(users.values())


# GET AVAILABLE ROLES

def get_available_roles(db: Session):

    query = select(Role).order_by(Role.id)

    return db.scalars(query).all()


# ASSIGN ROLE

def assign_role(
    organization_id: int,
    user_id: int,
    role_id: int,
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

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active user not found"
        )

    membership = db.scalar(
        select(UserRole.user_id)
        .where(
            UserRole.user_id == user_id,
            UserRole.organization_id == organization_id
        )
        .limit(1)
    )

    if membership is None:
        raise HTTPException(
            status_code=404,
            detail="User is not a member of this organization"
        )

    role = db.get(Role, role_id)

    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )

    role_name = role.name

    query = (
        insert(UserRole)
        .values(
            user_id=user_id,
            organization_id=organization_id,
            role_id=role_id
        )
        .on_conflict_do_nothing(
            index_elements=[
                "user_id",
                "organization_id",
                "role_id"
            ]
        )
    )

    result = db.execute(query)

    if result.rowcount == 0:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Role already assigned"
        )

    db.commit()

    return {
        "message": "Role assigned successfully",
        "user_id": user_id,
        "organization_id": organization_id,
        "role_id": role_id,
        "role_name": role_name
    }


# REMOVE ROLE

def remove_role(
    organization_id: int,
    user_id: int,
    role_id: int,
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

    assignment = db.get(
        UserRole,
        (user_id, organization_id, role_id)
    )

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Role assignment not found"
        )

    role = db.get(Role, role_id)

    role_name = role.name

    if role_name == "admin":

        remaining_admins = db.scalar(
            select(func.count(UserRole.user_id))
            .select_from(UserRole)
            .join(User, UserRole.user_id == User.id)
            .where(
                UserRole.organization_id == organization_id,
                UserRole.role_id == role_id,
                UserRole.user_id != user_id,
                User.is_active.is_(True)
            )
        )

        if remaining_admins == 0:
            raise HTTPException(
                status_code=409,
                detail="Cannot remove the last active admin"
            )

    role_count = db.scalar(
        select(func.count(UserRole.role_id))
        .where(
            UserRole.user_id == user_id,
            UserRole.organization_id == organization_id
        )
    )

    if role_count <= 1:
        raise HTTPException(
            status_code=409,
            detail="Cannot remove the user's final role"
        )

    db.delete(assignment)

    db.commit()

    return {
        "message": "Role removed successfully",
        "user_id": user_id,
        "organization_id": organization_id,
        "role_id": role_id,
        "role_name": role_name
    }


# REMOVE ORGANIZATION MEMBER

def remove_organization_member(
    organization_id: int,
    user_id: int,
    removed_by: int,
    db: Session
):

    # Lock the organization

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

    # Prevent self-removal

    if user_id == removed_by:
        raise HTTPException(
            status_code=409,
            detail="You cannot remove yourself"
        )

    # Retrieve the member's roles

    roles = db.scalars(
        select(Role.name)
        .select_from(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .where(
            UserRole.organization_id == organization_id,
            UserRole.user_id == user_id
        )
    ).all()

    if not roles:
        raise HTTPException(
            status_code=404,
            detail="Organization member not found"
        )

    # Protect the last active Admin

    if "admin" in roles:

        remaining_admins = db.scalar(
            select(func.count(UserRole.user_id))
            .select_from(UserRole)
            .join(User, UserRole.user_id == User.id)
            .join(Role, UserRole.role_id == Role.id)
            .where(
                UserRole.organization_id == organization_id,
                UserRole.user_id != user_id,
                Role.name == "admin",
                User.is_active.is_(True)
            )
        )

        if remaining_admins == 0:
            raise HTTPException(
                status_code=409,
                detail="Cannot remove the last active admin"
            )

    target_user = db.get(User, user_id)

    removed_roles = list(roles)

    try:

        # Delete all roles in this organization

        query = (
            delete(UserRole)
            .where(
                UserRole.organization_id == organization_id,
                UserRole.user_id == user_id
            )
        )

        db.execute(query)

        # Cancel pending invitations for this member

        invitation_query = (
            update(Invitation)
            .where(
                Invitation.organization_id == organization_id,
                Invitation.email == target_user.email.lower(),
                Invitation.status == "pending"
            )
            .values(status="cancelled")
        )

        db.execute(invitation_query)

        db.commit()

    except Exception:

        db.rollback()
        raise

    return {
        "message": "Organization member removed successfully",
        "user_id": user_id,
        "organization_id": organization_id,
        "removed_roles": removed_roles
    }