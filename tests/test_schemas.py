from datetime import date, time

import pytest
from pydantic import ValidationError

from app.schemas import AppointmentIn, PatientIn


def test_appointment_rejects_invalid_time_range():
    with pytest.raises(ValidationError):
        AppointmentIn(patient_id=1, doctor_id=1, appointment_date=date.today(), start_time=time(11), end_time=time(10), reason_for_visit="Checkup")


def test_patient_rejects_invalid_age():
    with pytest.raises(ValidationError):
        PatientIn(full_name="Test", age=150, gender="other", phone_number="123", address="Address", emergency_contact="456")

