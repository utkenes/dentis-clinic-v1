# Dentis Clinic — Database Backup and Restore Operations Runbook

This document details operational procedures for backing up, restoring, and verifying the Dentis PostgreSQL database.

---

## 1. Backup Strategy

### What to Back Up
- PostgreSQL database: `dental_db` (Contains clinics, users, patients, doctors, services, schedules, appointments, notifications, patient preferences, and audit logs).

### Recommended Frequency & Retention
- **Frequency**: Daily full backup + hourly WAL (Write-Ahead Logging) archiving for point-in-time recovery.
- **Retention Policy**: Retain daily backups for 30 days, weekly backups for 90 days, monthly backups for 1 year.

---

## 2. Creating a Backup

### Command (Docker / Production Container)
```bash
docker exec -t dentis_postgres pg_dump -U postgres -F c -b -v -f /tmp/dentis_backup_$(date +%Y%m%d_%H%M%S).dump dental_db
docker cp dentis_postgres:/tmp/dentis_backup_*.dump ./backups/
```

### Direct PostgreSQL Command
```bash
pg_dump -h localhost -p 5432 -U postgres -F c -b -v -f dentis_backup_$(date +%Y%m%d_%H%M%S).dump dental_db
```

---

## 3. Restoring from a Backup

> [!WARNING]
> Restores MUST first be executed and verified in a non-production (staging/test) environment before running against production database instances.

### Restore Procedure
1. Terminate active database connections:
```sql
SELECT pg_terminate_backend(pg_stat_activity.pid)
FROM pg_stat_activity
WHERE pg_stat_activity.datname = 'dental_db'
  AND pid <> pg_backend_pid();
```

2. Drop and recreate target database:
```sql
DROP DATABASE IF EXISTS dental_db;
CREATE DATABASE dental_db;
```

3. Restore database using `pg_restore`:
```bash
docker cp ./backups/dentis_backup_TARGET.dump dentis_postgres:/tmp/restore.dump
docker exec -t dentis_postgres pg_restore -U postgres -d dental_db -v /tmp/restore.dump
```

---

## 4. Verifying a Restored Backup

Run sanity checks using `psql`:
```sql
\c dental_db
SELECT count(*) FROM clinics;
SELECT count(*) FROM users;
SELECT count(*) FROM appointments;
SELECT count(*) FROM notifications;
SELECT count(*) FROM audit_logs;
```

Verify application readiness after restore:
```bash
curl -i http://localhost:8000/ready
```
Expected output: `HTTP/1.1 200 OK` with `{"status":"ready","database":"connected"}`.
