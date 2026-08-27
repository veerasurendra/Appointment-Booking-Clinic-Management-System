__all__ = [
    "AppointmentIn",
    "AppointmentOut",
    "AppointmentUpdate",
    "DoctorIn",
    "DoctorOut",
    "MedicalRecordOut",
    "ORMModel",
    "Page",
    "PatientIn",
    "PatientOut",
    "PrescriptionIn",
    "PrescriptionOut",
    "PrescriptionUpdate",
    "TokenOut",
    "UserCreate",
    "UserOut",
]

_SCHEMA_MODULES = {
    "AppointmentIn": "app.schemas.clinic",
    "AppointmentOut": "app.schemas.clinic",
    "AppointmentUpdate": "app.schemas.clinic",
    "DoctorIn": "app.schemas.doctor",
    "DoctorOut": "app.schemas.doctor",
    "MedicalRecordOut": "app.schemas.clinic",
    "ORMModel": "app.schemas.base",
    "Page": "app.schemas.base",
    "PatientIn": "app.schemas.clinic",
    "PatientOut": "app.schemas.clinic",
    "PrescriptionIn": "app.schemas.clinic",
    "PrescriptionOut": "app.schemas.clinic",
    "PrescriptionUpdate": "app.schemas.clinic",
    "TokenOut": "app.schemas.auth",
    "UserCreate": "app.schemas.auth",
    "UserOut": "app.schemas.auth",
}


def __getattr__(name: str):
    if name not in _SCHEMA_MODULES:
        raise AttributeError(f"module 'app.schemas' has no attribute {name!r}")

    from importlib import import_module

    value = getattr(import_module(_SCHEMA_MODULES[name]), name)
    globals()[name] = value
    return value
