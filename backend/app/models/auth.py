"""Authentication and user models."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=150, description="Username or email")
    password: str = Field(..., min_length=1, max_length=256)


class UserPublic(BaseModel):
    id: str
    username: str
    email: EmailStr
    full_name: str
    role: Literal["admin", "staff", "user"]
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class AuthSessionResponse(BaseModel):
    user: UserPublic
    session_expires_at: datetime
    session_timeout_minutes: int


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=256)


class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=10, max_length=256)
    role: Literal["admin", "staff"] = "staff"
