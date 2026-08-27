# Database Schema Diagram

```mermaid
erDiagram
    USERS ||--o| DOCTORS : "links account"
    USERS ||--o{ MEDICAL_RECORDS : uploads
    USERS ||--o{ APPOINTMENT_AUDIT_LOGS : changes
    DOCTORS ||--o{ APPOINTMENTS : receives
    PATIENTS ||--o{ APPOINTMENTS : books
    APPOINTMENTS ||--o| PRESCRIPTIONS : creates
    PATIENTS ||--o{ PRESCRIPTIONS : receives
    DOCTORS ||--o{ PRESCRIPTIONS : writes
    PATIENTS ||--o{ MEDICAL_RECORDS : owns

    USERS {
      int id PK
      string email UK
      enum role
      bool is_active
    }
    DOCTORS {
      int id PK
      int user_id FK
      string specialization
      decimal consultation_fee
    }
    PATIENTS {
      int id PK
      string full_name
      string phone_number UK
    }
    APPOINTMENTS {
      int id PK
      string appointment_number UK
      int patient_id FK
      int doctor_id FK
      date appointment_date
      time start_time
      time end_time
      enum status
    }
    PRESCRIPTIONS {
      int id PK
      int appointment_id FK
      int doctor_id FK
      int patient_id FK
    }
    MEDICAL_RECORDS {
      int id PK
      int patient_id FK
      string stored_name UK
    }
    APPOINTMENT_AUDIT_LOGS {
      int id PK
      int appointment_id FK
      int changed_by FK
      string action
    }
```

The partial `uq_active_doctor_slot` index protects exact doctor/date/start-time combinations while allowing cancelled/no-show slots to be reused. Application-level overlap checks additionally prevent partially overlapping appointments.
