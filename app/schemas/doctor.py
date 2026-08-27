from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.base import ORMModel


class DoctorIn(BaseModel):
    user_id: int | None = None
    full_name: str
    specialization: str
    qualification: str
    phone_number: str
    email: EmailStr
    consultation_fee: Decimal = Field(ge=0)
    available_timings: str


class DoctorOut(DoctorIn, ORMModel):
    id: int
    is_active: bool
