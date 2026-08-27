from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User, UserRole
from app.routers import appointments, auth, doctor, medical_records, patients, prescriptions, reports


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        legacy_admin = db.scalar(select(User).where(User.email == "admin@clinic.local"))
        if legacy_admin:
            legacy_admin.email = "admin@example.com"
            db.commit()
        if not db.scalar(select(User).where(User.role == UserRole.admin)):
            db.add(User(full_name="System Admin", 
                        email="admin@example.com", 
                        hashed_password=hash_password("Admin@123"), 
                        role=UserRole.admin)); 
            db.commit()
    yield


app = FastAPI(title=settings.APP_NAME, 
              version="1.0.0", 
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, 
                   allow_origins=settings.BACKEND_CORS_ORIGINS, 
                   allow_credentials=True, 
                   allow_methods=["*"], 
                   allow_headers=["*"])
for router in (
    auth.router, 
    doctor.router, 
    patients.router, 
    appointments.router, 
    prescriptions.router, 
    medical_records.router, 
    reports.router): 
    app.include_router(router)


@app.get("/health", tags=["System"])
def health(): return {"status": "healthy"}
