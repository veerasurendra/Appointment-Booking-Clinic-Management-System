__all__ = [
    "Appointment",
    "AppointmentAuditLog",
    "AppointmentStatus",
    "Doctor",
    "MedicalRecord",
    "Patient",
    "Prescription",
    "User",
    "UserRole",
]

_MODEL_MODULES = {
    "Appointment": "app.models.clinic",
    "AppointmentAuditLog": "app.models.clinic",
    "AppointmentStatus": "app.models.enums",
    "Doctor": "app.models.doctor",
    "MedicalRecord": "app.models.clinic",
    "Patient": "app.models.clinic",
    "Prescription": "app.models.clinic",
    "User": "app.models.auth",
    "UserRole": "app.models.enums",
}


def import_all_models() -> None:
    from importlib import import_module

    for module in {"app.models.auth", "app.models.clinic", "app.models.doctor"}:
        import_module(module)


def __getattr__(name: str):
    if name not in _MODEL_MODULES:
        raise AttributeError(f"module 'app.models' has no attribute {name!r}")

    from importlib import import_module

    value = getattr(import_module(_MODEL_MODULES[name]), name)
    globals()[name] = value
    return value
