from pydantic import BaseModel, EmailStr, Field

from app.models.enums import UserRole
from app.schemas.base import ORMModel


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: UserRole


class UserOut(ORMModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
