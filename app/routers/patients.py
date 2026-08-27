from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models import Patient, User, UserRole
from app.schemas import PatientIn, PatientOut

router = APIRouter(prefix="/patients", tags=["Patients"])
staff = require_roles(UserRole.admin, UserRole.receptionist)


@router.post("", response_model=PatientOut, status_code=201)
def create(data: PatientIn, db: Session = Depends(get_db), _: User = Depends(staff)):
    patient = Patient(**data.model_dump()); db.add(patient); db.commit(); db.refresh(patient); return patient


@router.get("", response_model=list[PatientOut])
def list_patients(search: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    stmt = select(Patient).where(Patient.is_active.is_(True))
    if search: stmt = stmt.where(func.lower(Patient.full_name).contains(search.lower()))
    return db.scalars(stmt.order_by(Patient.full_name).offset((page - 1) * page_size).limit(page_size)).all()


@router.get("/{patient_id}", response_model=PatientOut)
def get(patient_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    patient = db.get(Patient, patient_id)
    if not patient: raise HTTPException(404, "Patient not found")
    return patient


@router.put("/{patient_id}", response_model=PatientOut)
def update(patient_id: int, data: PatientIn, db: Session = Depends(get_db), _: User = Depends(staff)):
    patient = db.get(Patient, patient_id)
    if not patient: raise HTTPException(404, "Patient not found")
    for key, value in data.model_dump().items(): setattr(patient, key, value)
    db.commit(); db.refresh(patient); return patient


@router.delete("/{patient_id}", status_code=204)
def delete(patient_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    patient = db.get(Patient, patient_id)
    if not patient: raise HTTPException(404, "Patient not found")
    patient.is_active = False; db.commit()

