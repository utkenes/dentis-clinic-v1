# System Architecture & Tenant Isolation Model

## Overview
The White-Label Dental Clinic Platform employs a **Modular Monolith** architecture backed by a single multi-tenant PostgreSQL database.

## Tenant Isolation Strategy
Each clinic is identified by a unique `id` and `slug`.
All clinic-specific entities maintain a foreign key reference: `clinic_id`.

Entities bound to a clinic:
- `users` (staff and admin, patient clinic linkage)
- `patients`
- `doctors`
- `services`
- `doctor_schedules`
- `doctor_time_off`
- `appointments`
- `notifications`

### Authorization & JWT Enforcement
When a user authenticates, the generated JWT token embeds claims:
```json
{
  "sub": "user_id",
  "role": "PATIENT | STAFF | ADMIN",
  "clinic_id": 1
}
```
All API queries verify `clinic_id` matches the authenticated context or route parameter, guaranteeing tenant isolation across all endpoints.

## Database Schema Model
```text
Clinic (1) <--- (N) User
Clinic (1) <--- (N) Patient (1) <--- (1) User
Clinic (1) <--- (N) Doctor
Clinic (1) <--- (N) Service
Doctor (N) <---> (N) Service (via DoctorService)
Doctor (1) <--- (N) DoctorSchedule
Doctor (1) <--- (N) DoctorTimeOff
Clinic (1) <--- (N) Appointment (Patient, Doctor, Service)
Clinic (1) <--- (N) Notification
```
