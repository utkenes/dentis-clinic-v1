# Dentis Clinic — Analytics & Reporting Engine Documentation

## 1. Overview & Architecture
Dentis Clinic provides a centralized, performant analytics engine (`app/services/analytics_service.py`).
All queries execute on the primary transactional PostgreSQL database using optimized index structures.

## 2. Time Window Semantics
Supported ranges (`AnalyticsTimeWindow`):
- `TODAY`: Current UTC day (00:00 to now)
- `LAST_7_DAYS`: Past 7 full days
- `LAST_30_DAYS`: Past 30 full days (Default)
- `THIS_MONTH`: First day of current month to now
- `LAST_MONTH`: Full previous calendar month
- `THIS_QUARTER`: First day of current quarter to now
- `CUSTOM`: Validated `start_date` and `end_date` (ISO 8601)

## 3. Metrics & Formulas
- **Completion Rate**: `(completed_appointments / total_appointments) * 100` (Returns `0.0` if total == 0).
- **No-Show Rate**: `(no_show_appointments / total_appointments) * 100`.
- **Waiting Room Delay**: `treatment_started_at - arrived_at` (minutes).
- **Scheduled Start Delay**: `treatment_started_at - start_datetime` (minutes).
- **Treatment Duration**: `treatment_completed_at - treatment_started_at` (minutes).
- **Recall Conversion Rate**: `(completed_recalls / total_recalls) * 100`.
- **Sterilization Success Rate**: `(completed_cycles / (completed_cycles + failed_cycles)) * 100`.

## 4. Privacy & Authorization
- Accessible via `/admin/analytics/*` for `CLINIC_OWNER` and `ADMIN` with `analytics` plan entitlement.
- Doctors can only view their own personal operational summary via `/doctor/analytics`.
- Exports (`/admin/analytics/export`) generate CSV files and log `ANALYTICS_REPORT_EXPORTED` audit events.
