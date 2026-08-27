from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models import Appointment, Doctor, Prescription, User, UserRole
from app.schemas import PrescriptionIn, PrescriptionOut, PrescriptionUpdate
from app.tasks import send_email

router = APIRouter(prefix="/prescriptions", tags=["Prescriptions"])


def current_doctor(db: Session, user: User) -> Doctor:
    doctor = db.scalar(select(Doctor).where(Doctor.user_id == user.id))
    if not doctor: raise HTTPException(403, "Doctor profile is not linked to this user")
    return doctor


@router.post("", response_model=PrescriptionOut, status_code=201)
def create(data: PrescriptionIn, tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(require_roles(UserRole.doctor))):
    doctor = current_doctor(db, user); appointment = db.get(Appointment, data.appointment_id)
    if not appointment: raise HTTPException(404, "Appointment not found")
    if appointment.doctor_id != doctor.id: raise HTTPException(403, "Not your appointment")
    prescription = Prescription(doctor_id=doctor.id, patient_id=appointment.patient_id, **data.model_dump())
    db.add(prescription); db.commit(); db.refresh(prescription)
    tasks.add_task(send_email, f"patient-{appointment.patient_id}@example.com", "Prescription created", "Your prescription is now available.")
    return prescription


@router.get("", response_model=list[PrescriptionOut])
def list_prescriptions(patient_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Prescription)
    if patient_id: stmt = stmt.where(Prescription.patient_id == patient_id)
    if user.role == UserRole.doctor: stmt = stmt.where(Prescription.doctor_id == current_doctor(db, user).id)
    return db.scalars(stmt.order_by(Prescription.created_at.desc())).all()


@router.get("/{prescription_id}", response_model=PrescriptionOut)
def get(prescription_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = db.get(Prescription, prescription_id)
    if not item: raise HTTPException(404, "Prescription not found")
    return item


@router.put("/{prescription_id}", response_model=PrescriptionOut)
def update(prescription_id: int, data: PrescriptionUpdate, db: Session = Depends(get_db), user: User = Depends(require_roles(UserRole.doctor))):
    item = db.get(Prescription, prescription_id); doctor = current_doctor(db, user)
    if not item: raise HTTPException(404, "Prescription not found")
    if item.doctor_id != doctor.id: raise HTTPException(403, "Not your prescription")
    for key, value in data.model_dump(exclude_none=True).items(): setattr(item, key, value)
    db.commit(); db.refresh(item); return item

