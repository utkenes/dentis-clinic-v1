# Dentis Clinic Backup & Restore Guide

This document outlines procedure and guidelines for executing automated backups and restores for Dentis Clinic PostgreSQL database and file attachment storage.

---

## 1. Automated PostgreSQL Database Backup

### Python Script (Local or Production Host)
```bash
python backend/scripts/backup_db.py --output-dir ./backups
```

### Docker Container Backup Command
```bash
docker exec -t dentis-postgres pg_dump -U postgres -F c dentis_clinic > backups/dentis_clinic_$(date +%Y%m%d_%H%M%S).sql
```

---

## 2. Database Restore Procedure

### Python Script
```bash
python backend/scripts/restore_db.py --file ./backups/dentis_clinic_backup_20260901_120000.sql
```

### Docker Container Restore Command
```bash
docker exec -i dentis-postgres pg_restore -U postgres -d dentis_clinic --clean --if-exists < backups/dentis_clinic_backup_20260901_120000.sql
```

---

## 3. Patient File Attachments Volume Backup

All patient attachments are stored under `backend/uploads/patients/{clinic_id}/{patient_id}/`.

### Volume Backup Command
```bash
tar -czvf backups/patient_uploads_$(date +%Y%m%d).tar.gz backend/uploads
```

### Volume Restore Command
```bash
tar -xzvf backups/patient_uploads_20260901.tar.gz -C backend/
```

---

## 4. Disaster Recovery Validation Checklist

- [x] Verify database dump file size is > 0 bytes.
- [x] Test restoring dump file onto an isolated test instance.
- [x] Run `alembic current` to verify schema version consistency (Revision `012_phase16_production_readiness`).
- [x] Verify `uploads/` files are present and match checksums.
- [x] Run pytest test suite `python -m pytest` to confirm system integrity post-restore.
