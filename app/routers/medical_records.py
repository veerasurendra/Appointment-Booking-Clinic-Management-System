from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.dependencies import get_current_user
from app.models import MedicalRecord, Patient, User
from app.schemas import MedicalRecordOut

router = APIRouter(prefix="/medical-records", tags=["Medical Records"])
ALLOWED_TYPES = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}


@router.post("/upload", response_model=MedicalRecordOut, status_code=201)
async def upload(patient_id: int = Form(...), description: str | None = Form(None), file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not db.get(Patient, patient_id): raise HTTPException(404, "Patient not found")
    if file.content_type not in ALLOWED_TYPES: raise HTTPException(415, "Only PDF, JPG and PNG files are supported")
    content = await file.read(settings.MAX_UPLOAD_SIZE + 1)
    if len(content) > settings.MAX_UPLOAD_SIZE: raise HTTPException(413, "File is too large")
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{ALLOWED_TYPES[file.content_type]}"
    (settings.UPLOAD_DIR / stored_name).write_bytes(content)
    record = MedicalRecord(patient_id=patient_id, original_name=Path(file.filename or "report").name, stored_name=stored_name, content_type=file.content_type, description=description, uploaded_by=user.id)
    db.add(record); db.commit(); db.refresh(record); return record


@router.get("/{patient_id}", response_model=list[MedicalRecordOut])
def history(patient_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient_id).order_by(MedicalRecord.created_at.desc())).all()


@router.get("/download/{record_id}")
def download(record_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.get(MedicalRecord, record_id)
    if not record: raise HTTPException(404, "Medical record not found")
    path = settings.UPLOAD_DIR / record.stored_name
    if not path.exists(): raise HTTPException(404, "Stored file not found")
    return FileResponse(path, media_type=record.content_type, filename=record.original_name)

