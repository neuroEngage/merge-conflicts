from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.role import Role
from app.models.permission import Permission
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission


def get_user_access(user_id: int, db: Session):

    statement = (

        select(
            Organization.id.label("organization_id"),
            Organization.name.label("organization_name"),
            Role.name.label("role_name"),
            Permission.name.label("permission_name")
        )

        .select_from(UserRole)

        .join(
            Organization,
            UserRole.organization_id == Organization.id
        )

        .join(
            Role,
            UserRole.role_id == Role.id
        )

        .outerjoin(
            RolePermission,
            Role.id == RolePermission.role_id
        )

        .outerjoin(
            Permission,
            RolePermission.permission_id == Permission.id
        )

        .where(
            UserRole.user_id == user_id,
            Organization.is_active.is_(True)
        )

    )


    records = db.execute(statement).all()


    organizations = {}


    for record in records:

        organization_id = record.organization_id

        if organization_id not in organizations:

            organizations[organization_id] = {

                "organization_id": organization_id,

                "organization_name": record.organization_name,

                "roles": set(),

                "permissions": set()

            }


        organizations[organization_id]["roles"].add(
            record.role_name
        )


        if record.permission_name is not None:

            organizations[organization_id]["permissions"].add(
                record.permission_name
            )


    result = []


    for organization in organizations.values():

        result.append({

            "organization_id":
                organization["organization_id"],

            "organization_name":
                organization["organization_name"],

            "roles":
                sorted(organization["roles"]),

            "permissions":
                sorted(organization["permissions"])

        })


    return {

        "user_id": user_id,

        "organizations": result

    }