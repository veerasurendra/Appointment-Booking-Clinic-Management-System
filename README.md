# Appointment Booking & Clinic Management API

A production-style REST backend built with FastAPI, PostgreSQL, SQLAlchemy 2, JWT, Alembic, BackgroundTasks, Docker and Pytest.

## Included Features

- JWT login and Swagger Authorize support
- Role-based access for Admin, Doctor and Receptionist
- Doctor and patient management with soft deletion
- Appointment booking, rescheduling, status updates and cancellation
- Exact-slot database constraint plus overlapping-time validation
- Doctor access limited to assigned appointments
- Prescriptions with doctor ownership checks and patient history filters
- PDF/JPG/PNG medical-report upload, history and download
- Appointment confirmation and prescription email background tasks
- On-demand appointment reminder background endpoint
- Search, filtering, pagination and sorting
- Appointment audit logs and CSV export
- Admin dashboard and appointment/doctor reports
- Alembic migration, Docker Compose and unit tests

## Project Structure

```text
app/
  core/                 configuration, database, security
  routers/              REST endpoint modules
  dependencies.py       JWT identity and RBAC
  models.py             SQLAlchemy models
  schemas.py            Pydantic request/response models
  tasks.py              background email sender
alembic/                 database migrations
tests/                   Pytest tests
postman/                 collection and environment
database-schema.md       Mermaid ER diagram
```

## Run with Docker (recommended)

1. Copy `.env.example` to `.env`.
2. Replace `SECRET_KEY` with a strong random value.
3. Run:

```bash
docker compose up --build
```

Open Swagger at <http://localhost:8000/docs>.

The first startup creates a development admin:

- Email/Swagger username: `admin@example.com`
- Password: `Admin@123`

Change this seed behavior and credential before production use.

## Run Locally

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/macOS
alembic upgrade head
uvicorn app.main:app --reload
```

For local PostgreSQL, change the `.env` host from `db` to `localhost`.

## Authentication Flow

1. `POST /auth/login` uses form data: `username` contains the email and `password` contains the password.
2. Copy `access_token` from the response.
3. In Swagger, click **Authorize** and enter the token.
4. Admin can register Doctor or Receptionist accounts with `POST /auth/register`.
5. When creating a doctor profile, set `user_id` to the corresponding Doctor user's ID.

## Appointment Rules

- Receptionist/Admin can create, reschedule and cancel appointments.
- Doctors can view only appointments assigned to their linked doctor profile.
- Doctors may update only appointment status.
- Cancelled and No Show appointments release their time for another booking.
- Completed appointments remain historical and do not release the slot.
- Exact duplicate slots are prevented at database level; all overlapping time ranges are rejected by application logic.

## Background Tasks

Email runs after the response through FastAPI `BackgroundTasks`. If `SMTP_HOST` is blank, messages are printed as development stubs. Production reminders that must survive restarts should use a durable scheduler/queue; the included task function can be reused by that worker.

## Tests

```bash
pytest -q
```

## API Documentation and Deliverables

- Interactive Swagger: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`
- Postman collection: `postman/Clinic-Management.postman_collection.json`
- Postman environment: `postman/Local.postman_environment.json`
- Schema diagram: `database-schema.md`
- CSV export: `GET /appointments/export/csv`

Swagger screenshots should be captured after running the project because the interactive page is generated from the exact running OpenAPI schema.

## Production Checklist

- Replace the default secret and seeded admin credential.
- Serve behind HTTPS and configure exact CORS origins.
- Use a managed PostgreSQL database with backups.
- Store uploads in private object storage and scan files for malware.
- Replace email stubs with verified SMTP settings.
- Add refresh-token rotation and rate limiting if required by deployment policy.
