from datetime import datetime
from pydantic import BaseModel, EmailStr
from app.models import UserRole


# ── Auth ──────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    role: str


# ── User ──────────────────────────────────────────────
class UserBase(BaseModel):
    username: str
    email: str | None = None
    role: UserRole = UserRole.viewer
    is_active: bool = True


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None
    password: str | None = None


class UserResponse(UserBase):
    id: int
    created_at: datetime
    last_login: datetime | None = None

    model_config = {"from_attributes": True}
