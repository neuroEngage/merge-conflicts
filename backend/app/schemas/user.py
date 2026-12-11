from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)


class UserRegister(BaseModel):

    full_name: str = Field(
        min_length=1,
        max_length=100
    )

    email: EmailStr = Field(max_length=254)

    password: str = Field(
        min_length=15,
        max_length=128
    )

    @field_validator("full_name", mode="before")
    @classmethod
    def validate_name(cls, value):

        return value.strip() if isinstance(value, str) else value


class UserResponse(BaseModel):

    id: int
    full_name: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(
        from_attributes=True
    )


class UserLogin(BaseModel):

    email: EmailStr = Field(max_length=254)

    password: str = Field(
        min_length=1,
        max_length=128
    )


class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"


class LogoutResponse(BaseModel):

    message: str