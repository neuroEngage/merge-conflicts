from fastapi import APIRouter, Depends, Response

from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user import User

from app.core.dependencies import get_current_user

from app.schemas.access import UserAccessResponse

from app.services.access_service import get_user_access


router = APIRouter(

    prefix="/api/v1/auth",

    tags=["User Access"]

)


@router.get(
    "/me/access",
    response_model=UserAccessResponse
)
def read_user_access(

    response: Response,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    response.headers["Cache-Control"] = "no-store"

    return get_user_access(

        user_id=current_user.id,

        db=db

    )