from pydantic import Field

from schemas.common import ApiModel


class RegisterRequest(ApiModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=255)


class LoginRequest(ApiModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


class AuthUser(ApiModel):
    id: str
    username: str
    roles: list[str]


class AuthTokenResponse(ApiModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUser


class RolePermissionItem(ApiModel):
    code: str
    description: str


class RoleItem(ApiModel):
    name: str
    description: str
    permissions: list[RolePermissionItem]
