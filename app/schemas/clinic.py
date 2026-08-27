from datetime import date, datetime, time

from pydantic import BaseModel, Field, model_validator

from app.models.enums import AppointmentStatus
from app.schemas.base import ORMModel


class PatientIn(BaseModel):
    full_name: str
    age: int = Field(ge=0, le=130)
    gender: str
    phone_number: str
    address: str
    blood_group: str | None = None
    emergency_contact: str


class PatientOut(PatientIn, ORMModel):
    id: int
    is_active: bool


class AppointmentIn(BaseModel):
    patient_id: int
    doctor_id: int
    appointment_date: date
    start_time: time
    end_time: time
    reason_for_visit: str

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time")
        return self


class AppointmentUpdate(BaseModel):
    appointment_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    reason_for_visit: str | None = None
    status: AppointmentStatus | None = None


class AppointmentOut(ORMModel):
    id: int
    appointment_number: str
    patient_id: int
    doctor_id: int
    appointment_date: date
    start_time: time
    end_time: time
    reason_for_visit: str
    status: AppointmentStatus
    created_at: datetime


class PrescriptionIn(BaseModel):
    appointment_id: int
    diagnosis: str
    medicines: str
    dosage: str
    instructions: str
    follow_up_date: date | None = None


class PrescriptionUpdate(BaseModel):
    diagnosis: str | None = None
    medicines: str | None = None
    dosage: str | None = None
    instructions: str | None = None
    follow_up_date: date | None = None


class PrescriptionOut(PrescriptionIn, ORMModel):
    id: int
    doctor_id: int
    patient_id: int
    created_at: datetime


class MedicalRecordOut(ORMModel):
    id: int
    patient_id: int
    original_name: str
    content_type: str
    description: str | None
    created_at: datetime
