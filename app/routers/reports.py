from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import require_roles
from app.models import Appointment, AppointmentStatus, Doctor, Patient, User, UserRole

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    today = date.today()
    status_count = lambda status: db.scalar(select(func.count()).select_from(Appointment).where(Appointment.status == status)) or 0
    most = db.execute(select(Doctor.full_name, func.count(Appointment.id).label("visits")).join(Appointment).group_by(Doctor.id).order_by(desc("visits")).limit(1)).first()
    first_date = db.scalar(select(func.min(Appointment.appointment_date)))
    days = max((today - first_date).days + 1, 1) if first_date else 1
    total_appointments = db.scalar(select(func.count()).select_from(Appointment)) or 0
    return {"total_patients": db.scalar(select(func.count()).select_from(Patient).where(Patient.is_active.is_(True))) or 0, "total_doctors": db.scalar(select(func.count()).select_from(Doctor).where(Doctor.is_active.is_(True))) or 0, "todays_appointments": db.scalar(select(func.count()).select_from(Appointment).where(Appointment.appointment_date == today)) or 0, "upcoming_appointments": db.scalar(select(func.count()).select_from(Appointment).where(Appointment.appointment_date > today, Appointment.status.in_([AppointmentStatus.scheduled, AppointmentStatus.confirmed]))) or 0, "completed_appointments": status_count(AppointmentStatus.completed), "cancelled_appointments": status_count(AppointmentStatus.cancelled), "most_visited_doctor": most[0] if most else None, "average_daily_appointments": round(total_appointments / days, 2)}


@router.get("/appointments")
def appointment_report(from_date: date | None = None, to_date: date | None = None, db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    stmt = select(Appointment.status, func.count(Appointment.id)).group_by(Appointment.status)
    if from_date: stmt = stmt.where(Appointment.appointment_date >= from_date)
    if to_date: stmt = stmt.where(Appointment.appointment_date <= to_date)
    return {status.value: count for status, count in db.execute(stmt)}


@router.get("/doctors")
def doctor_report(db: Session = Depends(get_db), _: User = Depends(require_roles(UserRole.admin))):
    rows = db.execute(select(Doctor.id, Doctor.full_name, Doctor.specialization, func.count(Appointment.id)).outerjoin(Appointment).group_by(Doctor.id).order_by(Doctor.full_name)).all()
    return [{"doctor_id": r[0], "doctor_name": r[1], "specialization": r[2], "appointments": r[3]} for r in rows]

