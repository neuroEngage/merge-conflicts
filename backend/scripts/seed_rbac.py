
from sqlalchemy import select

from app.database import SessionLocal
from app.models.role import Role
from app.models.permission import Permission
from app.models.role_permission import RolePermission


ROLES = {
    "admin": "Administrative access",
    "analyst": "Data analysis and cleaning access",
    "viewer": "Read-only access"
}


PERMISSIONS = {
    "dashboard:view": "View dashboard",
    "dataset:view": "View datasets",
    "dataset:upload": "Upload datasets",
    "dataset:delete": "Delete datasets",
    "profiling:execute": "Perform data profiling",
    "assessment:execute": "Perform data assessment",
    "cleaning:execute": "Perform data cleaning",
    "rule:manage": "Manage data quality rules",
    "report:view": "View reports",
    "report:export": "Export reports",
    "analysis:schedule": "Schedule analysis",
    "user:manage": "Manage users",
    "role:assign": "Assign roles",
    "audit:view": "View audit logs"
}


ROLE_PERMISSIONS = {
    "admin": list(PERMISSIONS.keys()),

    "analyst": [
        "dashboard:view",
        "dataset:view",
        "dataset:upload",
        "profiling:execute",
        "assessment:execute",
        "cleaning:execute",
        "rule:manage",
        "report:view",
        "report:export",
        "analysis:schedule"
    ],

    "viewer": [
        "dashboard:view",
        "dataset:view",
        "report:view"
    ]
}


def seed_rbac():

    with SessionLocal() as db:

        try:

            # Create roles

            for name, description in ROLES.items():

                role = db.scalar(
                    select(Role).where(Role.name == name)
                )

                if role is None:
                    db.add(
                        Role(
                            name=name,
                            description=description
                        )
                    )

            db.flush()

            # Create permissions

            for name, description in PERMISSIONS.items():

                permission = db.scalar(
                    select(Permission).where(
                        Permission.name == name
                    )
                )

                if permission is None:
                    db.add(
                        Permission(
                            name=name,
                            description=description
                        )
                    )

            db.flush()

            # Create role-permission mappings

            for role_name, permission_names in ROLE_PERMISSIONS.items():

                role = db.scalar(
                    select(Role).where(Role.name == role_name)
                )

                for permission_name in permission_names:

                    permission = db.scalar(
                        select(Permission).where(
                            Permission.name == permission_name
                        )
                    )

                    existing_mapping = db.get(
                        RolePermission,
                        (role.id, permission.id)
                    )

                    if existing_mapping is None:

                        db.add(
                            RolePermission(
                                role_id=role.id,
                                permission_id=permission.id
                            )
                        )

            db.commit()

            print("RBAC seeding completed successfully.")

        except Exception:

            db.rollback()
            raise


if __name__ == "__main__":
    seed_rbac()
