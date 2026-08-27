from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models.auth import User, UserRole
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorIn, DoctorOut

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.post("", response_model=DoctorOut, status_code=201)
def create(data: DoctorIn, db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    doctor = Doctor(**data.model_dump())
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor


@router.get("", response_model=list[DoctorOut])
def list_doctors(search: str | None = None, specialization: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), sort: str = "full_name", db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    stmt = select(Doctor).where(Doctor.is_active.is_(True))
    if search:
        stmt = stmt.where(func.lower(Doctor.full_name).contains(search.lower()))
    if specialization:
        stmt = stmt.where(func.lower(Doctor.specialization) == specialization.lower())
    order = Doctor.specialization if sort == "specialization" else Doctor.full_name
    return db.scalars(stmt.order_by(order).offset((page - 1) * page_size).limit(page_size)).all()


@router.get("/{doctor_id}", response_model=DoctorOut)
def get(doctor_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found")
    return doctor


@router.put("/{doctor_id}", response_model=DoctorOut)
def update(doctor_id: int, data: DoctorIn, db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found")
    for key, value in data.model_dump().items():
        setattr(doctor, key, value)
    db.commit()
    db.refresh(doctor)
    return doctor


@router.delete("/{doctor_id}", status_code=204)
def delete(doctor_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found")
    doctor.is_active = False
    db.commit()
