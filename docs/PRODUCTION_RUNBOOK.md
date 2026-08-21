# Dentis Clinic — Production Operations Runbook

This runbook outlines operational procedures for deploying, operating, monitoring, and troubleshooting the Dentis Clinic platform.

---

## 1. Required Environment Variables

Ensure the following variables are configured in `.env` or container environment before startup:

| Variable | Description | Example / Requirement |
|---|---|---|
| `ENVIRONMENT` | Deployment stage | `production` (strictly validated on boot) |
| `SECRET_KEY` | JWT Signing Key | Must be 64-char random hex (Default key rejected in prod) |
| `POSTGRES_USER` | DB User | `postgres` |
| `POSTGRES_PASSWORD` | DB Password | Strong password (Default rejected in prod) |
| `POSTGRES_DB` | DB Name | `dental_db` |
| `POSTGRES_SERVER` | DB Host | `db` or host FQDN |
| `BACKEND_CORS_ORIGINS` | Allowed Frontend Origins | `["https://admin.dentisclinic.com"]` |
| `ALLOWED_HOSTS` | Trusted Host Headers | `["api.dentisclinic.com"]` |

---

## 2. Deployment Workflow & Migration Strategy

### Migration-on-Deploy Rule
Database migrations are run **once** before application process startup using `deploy.sh`:

```bash
# Execute deployment script
./scripts/deploy.sh
```

If migration fails, application deployment aborts visibly without serving traffic.

---

## 3. Health & Readiness Monitoring

- **Liveness Check**: `GET /health`
  - Returns `200 OK` `{"status":"ok"}`. Zero external dependencies.
- **Readiness Check**: `GET /ready`
  - Returns `200 OK` `{"status":"ready","database":"connected"}` if DB connection succeeds.
  - Returns `503 Service Unavailable` `{"status":"unhealthy","database":"disconnected"}` if DB is unreachable.

---

## 4. Notification Failure Inspection & Manual Retries

### Inspection
Administrators can inspect failed notification deliveries via API or Admin UI:
```bash
GET /api/v1/admin/notifications?status=FAILED
```

### Manual Retry Execution
> [!IMPORTANT]
> Manual notification retries require **ADMIN** role privileges. `SENT` notifications cannot be retried.

```bash
POST /api/v1/admin/notifications/{id}/retry
```
All manual retries produce an `AuditLog` entry with action `NOTIFICATION_RETRY` in the same database transaction.

---

## 5. Architectural Limitations & Single-Instance Notes

> [!WARNING]
> **Rate Limiter Single-Instance Limitation**
> The current in-memory rate limiter (`app/core/rate_limiter.py`) tracks request rates locally per process.
> **Before scaling horizontally across multiple worker nodes or containers, replace the in-memory limiter with a distributed Redis-backed rate limiter.**

---

## 6. Rollback Considerations

1. Roll back backend code image to previous container tag.
2. If schema rollback is needed, run Alembic downgrade:
```bash
cd backend && PYTHONPATH=. alembic downgrade -1
```
3. Re-check readiness: `curl http://localhost:8000/ready`.
