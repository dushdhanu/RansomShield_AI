from pydantic import BaseModel, Field, field_validator

from app.models import UserRole
from app.schemas.auth import UserOut, _normalize_email


class CreateUserRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=255)
    role: UserRole = UserRole.EMPLOYEE
    temporary_password: str | None = Field(default=None, max_length=128)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("temporary_password")
    @classmethod
    def validate_temp_password(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) < 8:
            raise ValueError("Temporary password must be at least 8 characters")
        return cleaned


class CreateUserResponse(BaseModel):
    user: UserOut
    temporary_password: str


class UserListResponse(BaseModel):
    users: list[UserOut]
