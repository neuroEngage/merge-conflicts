from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.organization import Organization
from app.models.refresh_token import RefreshToken

from app.core.security import verify_password


def deactivate_account(
    user_id: int,
    password: str,
    db: Session
):

    try:

        # LOCK ORGANIZATIONS IN CONSISTENT ORDER

        organizations = db.scalars(

            select(Organization)

            .order_by(Organization.id)

            .with_for_update()

        ).all()

        # LOCK USER ACCOUNT

        user = db.scalar(

            select(User)

            .where(User.id == user_id)

            .with_for_update()

            .execution_options(
                populate_existing=True
            )
        )

        if user is None or not user.is_active:

            raise HTTPException(
                status_code=401,
                detail="Invalid user account"
            )

        # VERIFY CURRENT PASSWORD

        if not verify_password(
            password,
            user.password_hash
        ):

            raise HTTPException(
                status_code=403,
                detail="Incorrect password"
            )

        # FIND ADMIN ROLE

        admin_role_id = db.scalar(

            select(Role.id)

            .where(Role.name == "admin")
        )

        if admin_role_id is None:

            raise HTTPException(
                status_code=500,
                detail="Admin role is not configured"
            )

        # FIND ORGANIZATIONS WHERE USER IS ADMIN

        admin_organizations = db.scalars(

            select(UserRole.organization_id)

            .where(

                UserRole.user_id == user_id,

                UserRole.role_id == admin_role_id
            )
        ).all()

        # PREVENT REMOVING THE LAST ACTIVE ADMIN

        for organization_id in admin_organizations:

            other_admin_count = db.scalar(

                select(func.count(UserRole.user_id))

                .join(
                    User,
                    User.id == UserRole.user_id
                )

                .where(

                    UserRole.organization_id
                    == organization_id,

                    UserRole.role_id
                    == admin_role_id,

                    UserRole.user_id != user_id,

                    User.is_active.is_(True)
                )
            )

            if other_admin_count == 0:

                raise HTTPException(

                    status_code=409,

                    detail=(
                        "Cannot deactivate account "
                        "because you are the last "
                        "active admin of organization "
                        f"{organization_id}"
                    )
                )

        # DEACTIVATE USER ACCOUNT

        user.is_active = False

        # REVOKE ALL REFRESH TOKENS

        db.execute(

            update(RefreshToken)

            .where(

                RefreshToken.user_id == user_id,

                RefreshToken.revoked_at.is_(None)
            )

            .values(
                revoked_at=datetime.now(timezone.utc)
            )
        )

        db.commit()

    except Exception:

        db.rollback()

        raise

    return {

        "message": "Account deactivated successfully",

        "is_active": False
    }