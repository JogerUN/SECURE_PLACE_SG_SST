from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
)

from app.core.schemas import ORMModel


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: str = "employee"


class UserResponse(ORMModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    role: str | None = None
    is_active: bool | None = None


class AuditEventResponse(ORMModel):
    id: int
    actor_id: int | None
    action: str
    entity_type: str
    entity_id: str
    occurred_at: datetime
    details: str | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
