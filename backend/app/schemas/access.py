from pydantic import BaseModel


class OrganizationAccessResponse(BaseModel):

    organization_id: int

    organization_name: str

    roles: list[str]

    permissions: list[str]


class UserAccessResponse(BaseModel):

    user_id: int

    organizations: list[OrganizationAccessResponse]