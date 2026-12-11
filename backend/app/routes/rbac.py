
from fastapi import APIRouter, Depends

from app.models.user import User
from app.core.permissions import require_permission


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/test",
    tags=["RBAC Testing"]
)


@router.get("/datasets")
def view_datasets(
    organization_id: int,
    current_user: User = Depends(
        require_permission("dataset:view")
    )
):
    return {
        "message": "Dataset viewing permission granted",
        "user": current_user.email,
        "organization_id": organization_id
    }


@router.post("/datasets")
def upload_dataset(
    organization_id: int,
    current_user: User = Depends(
        require_permission("dataset:upload")
    )
):
    return {
        "message": "Dataset upload permission granted",
        "user": current_user.email,
        "organization_id": organization_id
    }


@router.delete("/datasets")
def delete_dataset(
    organization_id: int,
    current_user: User = Depends(
        require_permission("dataset:delete")
    )
):
    return {
        "message": "Dataset deletion permission granted",
        "user": current_user.email,
        "organization_id": organization_id
    }


@router.get("/users")
def manage_users(
    organization_id: int,
    current_user: User = Depends(
        require_permission("user:manage")
    )
):
    return {
        "message": "User management permission granted",
        "user": current_user.email,
        "organization_id": organization_id
    }
