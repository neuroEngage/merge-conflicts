from pydantic import BaseModel, Field


class AccountDeactivationRequest(BaseModel):

    password: str = Field(
        min_length=1,
        max_length=128
    )


class AccountDeactivationResponse(BaseModel):

    message: str
    is_active: bool