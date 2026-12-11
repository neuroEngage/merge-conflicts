from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class InvitationCreate(BaseModel):

    email: EmailStr = Field(max_length=254)
    role_id: int = Field(gt=0)


class InvitationResponse(BaseModel):

    id: int
    organization_id: int
    email: EmailStr
    role_id: int
    status: str
    expires_at: datetime
    invitation_token: str


class InvitationAccept(BaseModel):

    invitation_token: str = Field(
        min_length=43,
        max_length=43
    )


class InvitationAcceptResponse(BaseModel):

    message: str
    organization_id: int
    user_id: int
    role_id: int
    role_name: str


class InvitationListResponse(BaseModel):

    id: int
    organization_id: int
    email: EmailStr
    role_id: int
    role_name: str
    invited_by: int
    status: str
    created_at: datetime
    expires_at: datetime
    accepted_at: datetime | None = None


class InvitationCancelResponse(BaseModel):

    message: str
    invitation_id: int
    organization_id: int
    status: str