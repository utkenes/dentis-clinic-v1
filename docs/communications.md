# Dentis Clinic — Communication Automation & Queue Engine

## 1. Overview & Architecture
The Phase 19 Communication Engine automates routine operational patient messaging (appointment reminders, recall alerts, post-treatment care follow-ups).

## 2. Idempotency & Worker Concurrency
- **DB Unique Constraint**: `CommunicationMessage` enforces `UniqueConstraint("clinic_id", "event_key")`. Mükerrer gönderim denemeleri DB seviyesinde reddedilir.
- **Transaction-Safe Claiming**: Worker query uses `SELECT ... FOR UPDATE SKIP LOCKED` to ensure multi-worker worker processes never claim or execute the same message twice.
- **Stale Processing Recovery**: Messages stuck in `PROCESSING` status longer than 5 minutes due to worker crash are automatically recovered back to `QUEUED`.

## 3. Template Engine & Allowlisted Variables
Variables are strictly allowlisted:
- `patient_name`, `doctor_name`, `appointment_date`, `appointment_time`, `clinic_name`, `recall_date`, `instruction_title`.
- Unknown variables in templates raise a deterministic `400 TEMPLATE_VARIABLE_INVALID` validation error.

## 4. Quotas & Entitlements
- **SMS Entitlement**: Requires `sms_notifications` feature entitlement.
- **Single Quota Deduction**: SMS quota (`max_monthly_sms`) is deducted ONCE upon provider send acceptance (`quota_consumed = True`). Retries do NOT deduct quota twice.
- **Patient Preferences**: Respects patient preference settings (`email_enabled`, `sms_enabled`, `in_app_enabled`, `appointment_reminders_enabled`). Disabled preferences mark message `SKIPPED`.
- **Tenant Lifecycle Guard**: Automated communications for `SUSPENDED` / `CANCELLED` clinics are automatically cancelled/skipped by policy.
