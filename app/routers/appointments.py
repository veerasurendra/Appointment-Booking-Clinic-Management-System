import csv
import io
import json
from datetime import date
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models import Appointment, AppointmentAuditLog, AppointmentStatus, Doctor, Patient, User, UserRole
from app.schemas import AppointmentIn, AppointmentOut, AppointmentUpdate
from app.tasks import send_email

router = APIRouter(prefix="/appointments", tags=["Appointments"])
schedulers = require_roles(UserRole.admin, UserRole.receptionist)


def doctor_for_user(db: Session, user: User) -> Doctor | None:
    return db.scalar(select(Doctor).where(Doctor.user_id == user.id))


@router.post("", response_model=AppointmentOut, status_code=201)
def create(data: AppointmentIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(schedulers)):
    patient, doctor = db.get(Patient, data.patient_id), db.get(Doctor, data.doctor_id)
    if not patient or not doctor: raise HTTPException(404, "Patient or doctor not found")
    overlap = db.scalar(select(Appointment.id).where(Appointment.doctor_id == data.doctor_id, Appointment.appointment_date == data.appointment_date, Appointment.status.notin_([AppointmentStatus.cancelled, AppointmentStatus.no_show]), Appointment.start_time < data.end_time, Appointment.end_time > data.start_time))
    if overlap: raise HTTPException(409, "Doctor is already booked during this time")
    appointment = Appointment(appointment_number=f"APT-{date.today():%Y%m%d}-{uuid4().hex[:6].upper()}", **data.model_dump())
    db.add(appointment)
    try: db.flush()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, "Doctor is already booked for this slot")
    db.add(AppointmentAuditLog(appointment_id=appointment.id, changed_by=user.id, action="created", new_values=json.dumps(data.model_dump(), default=str)))
    db.commit(); db.refresh(appointment)
    background_tasks.add_task(send_email, f"patient-{patient.id}@example.com", "Appointment confirmed", f"Your appointment {appointment.appointment_number} is scheduled.")
    return appointment


@router.get("", response_model=list[AppointmentOut])
def list_appointments(patient_name: str | None = None, doctor_name: str | None = None, appointment_number: str | None = None, appointment_status: AppointmentStatus | None = None, appointment_date: date | None = None, specialization: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), sort: str = "appointment_date", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Appointment).join(Patient).join(Doctor)
    if user.role == UserRole.doctor:
        doctor = doctor_for_user(db, user)
        if not doctor: return []
        stmt = stmt.where(Appointment.doctor_id == doctor.id)
    if patient_name: stmt = stmt.where(func.lower(Patient.full_name).contains(patient_name.lower()))
    if doctor_name: stmt = stmt.where(func.lower(Doctor.full_name).contains(doctor_name.lower()))
    if appointment_number: stmt = stmt.where(Appointment.appointment_number == appointment_number)
    if appointment_status: stmt = stmt.where(Appointment.status == appointment_status)
    if appointment_date: stmt = stmt.where(Appointment.appointment_date == appointment_date)
    if specialization: stmt = stmt.where(func.lower(Doctor.specialization) == specialization.lower())
    order = Appointment.created_at.desc() if sort == "created_at" else Appointment.appointment_date.asc()
    return db.scalars(stmt.order_by(order, Appointment.start_time).offset((page - 1) * page_size).limit(page_size)).all()


@router.get("/export/csv")
def export_csv(db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin, UserRole.receptionist))):
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(["appointment_number", "patient", "doctor", "date", "start_time", "status", "reason"])
    for a in db.scalars(select(Appointment).join(Patient).join(Doctor).order_by(Appointment.appointment_date)).all():
        writer.writerow([a.appointment_number, a.patient.full_name, a.doctor.full_name, a.appointment_date, a.start_time, a.status.value, a.reason_for_visit])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=appointments.csv"})


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get(appointment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Appointment not found")
    if user.role == UserRole.doctor:
        doctor = doctor_for_user(db, user)
        if not doctor or doctor.id != appointment.doctor_id: raise HTTPException(403, "Not your appointment")
    return appointment


@router.post("/{appointment_id}/reminder", status_code=202)
def send_reminder(appointment_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), _: User = Depends(schedulers)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Appointment not found")
    background_tasks.add_task(send_email, f"patient-{appointment.patient_id}@example.com", "Appointment reminder", f"Reminder: appointment {appointment.appointment_number} is on {appointment.appointment_date} at {appointment.start_time}.")
    return {"message": "Appointment reminder queued"}


@router.put("/{appointment_id}", response_model=AppointmentOut)
def update(appointment_id: int, data: AppointmentUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Appointment not found")
    if user.role == UserRole.doctor:
        doctor = doctor_for_user(db, user)
        if not doctor or doctor.id != appointment.doctor_id: raise HTTPException(403, "Not your appointment")
        if any(v is not None for k, v in data.model_dump().items() if k != "status"): raise HTTPException(403, "Doctors may only update status")
    elif user.role not in (UserRole.admin, UserRole.receptionist): raise HTTPException(403, "Insufficient permissions")
    old = {k: str(getattr(appointment, k)) for k in data.model_dump(exclude_none=True)}
    candidate_date = data.appointment_date or appointment.appointment_date
    candidate_start = data.start_time or appointment.start_time
    candidate_end = data.end_time or appointment.end_time
    if candidate_end <= candidate_start: raise HTTPException(422, "end_time must be later than start_time")
    if data.appointment_date or data.start_time or data.end_time:
        conflict = db.scalar(select(Appointment.id).where(Appointment.id != appointment.id, Appointment.doctor_id == appointment.doctor_id, Appointment.appointment_date == candidate_date, Appointment.status.notin_([AppointmentStatus.cancelled, AppointmentStatus.no_show]), Appointment.start_time < candidate_end, Appointment.end_time > candidate_start))
        if conflict: raise HTTPException(409, "Doctor is already booked during this time")
    for key, value in data.model_dump(exclude_none=True).items(): setattr(appointment, key, value)
    db.add(AppointmentAuditLog(appointment_id=appointment.id, changed_by=user.id, action="updated", old_values=json.dumps(old), new_values=json.dumps(data.model_dump(exclude_none=True), default=str)))
    db.commit(); db.refresh(appointment); return appointment


@router.delete("/{appointment_id}", status_code=204)
def cancel(appointment_id: int, db: Session = Depends(get_db), user: User = Depends(schedulers)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment: raise HTTPException(404, "Appointment not found")
    old = appointment.status; appointment.status = AppointmentStatus.cancelled
    db.add(AppointmentAuditLog(appointment_id=appointment.id, changed_by=user.id, action="cancelled", old_values=old.value, new_values=AppointmentStatus.cancelled.value)); db.commit()
