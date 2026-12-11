
from sqlalchemy import select

from app.database import SessionLocal
from app.models.user import User
from app.models.organization import Organization
from app.models.role import Role
from app.models.user_role import UserRole


ORGANIZATION_NAME = "Data Analyzer Demo"
ADMIN_EMAIL = "test@example.com"


def seed_organization():

    with SessionLocal() as db:

        try:

            # Find the existing user

            user = db.scalar(
                select(User).where(
                    User.email == ADMIN_EMAIL.lower()
                )
            )

            if user is None:
                raise ValueError("User not found")

            if not user.is_active:
                raise ValueError("User account is inactive")

            # Find the admin role

            role = db.scalar(
                select(Role).where(
                    Role.name == "admin"
                )
            )

            if role is None:
                raise ValueError("Admin role not found")

            # Find or create organization

            organization = db.execute(
                select(Organization).where(
                    Organization.name == ORGANIZATION_NAME
                )
            ).scalar_one_or_none()

            if organization is None:

                organization = Organization(
                    name=ORGANIZATION_NAME
                )

                db.add(organization)
                db.flush()

            if not organization.is_active:
                raise ValueError("Organization is inactive")

            # Check existing role assignment

            existing_assignment = db.get(
                UserRole,
                (user.id, organization.id, role.id)
            )

            if existing_assignment is None:

                assignment = UserRole(
                    user_id=user.id,
                    organization_id=organization.id,
                    role_id=role.id
                )

                db.add(assignment)

            db.commit()

            print("Organization setup completed.")
            print("Organization:", organization.name)
            print("User:", user.email)
            print("Role:", role.name)

        except Exception:

            db.rollback()
            raise


if __name__ == "__main__":
    seed_organization()
