from pydantic import BaseModel, EmailStr, ConfigDict, Field


class OrganizationMemberResponse(BaseModel):

    id: int
    full_name: str
    email: EmailStr
    is_active: bool
    roles: list[str]


class RoleResponse(BaseModel):

    id: int
    name: str
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)


class RoleAssignmentRequest(BaseModel):

    role_id: int = Field(gt=0)


class RoleAssignmentResponse(BaseModel):

    message: str
    user_id: int
    organization_id: int
    role_id: int
    role_name: str


class RoleRemovalResponse(BaseModel):

    message: str
    user_id: int
    organization_id: int
    role_id: int
    role_name: str


class MemberRemovalResponse(BaseModel):

    message: str
    user_id: int
    organization_id: int
    removed_roles: list[str]