# Dentis Clinic — Production Deployment Checklist

## Environment & Secrets
- [ ] Set `ENVIRONMENT=production` in `.env`.
- [ ] Provide strong, randomly generated `SECRET_KEY` (min 64 chars).
- [ ] Provide production `POSTGRES_PASSWORD` and `DATABASE_URL`.
- [ ] Set `CORS_ALLOWED_ORIGINS` to specific domain allowlist (No wildcard `*` with credentials).
- [ ] Configure `SECURITY_SCANNER_PROVIDER` to a real anti-malware provider (ClamAV or Cloud Scanner).

## Infrastructure & SSL/HTTPS
- [ ] Enable TLS/HTTPS on reverse proxy (Nginx / Caddy / Cloudflare).
- [ ] Configure `TRUSTED_HOSTS` with production domain names.
- [ ] Verify `X-Forwarded-Proto` and secure headers are passed correctly.

## Database & Backups
- [ ] Execute `alembic upgrade head` on production PostgreSQL.
- [ ] Schedule automated logical backups using `scripts/backup_postgres.py`.
- [ ] Run `scripts/restore_postgres_verification.py` to verify restore capability.

## Security Monitoring & Audits
- [ ] Verify `/health` and `/ready` endpoints return `200 OK`.
- [ ] Verify rate limiting is operational on authentication endpoints.
- [ ] Audit logs are persisted and monitored.
