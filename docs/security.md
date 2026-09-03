# Dentis Clinic — Security Architecture & Guidelines

## 1. Authentication & Password Security
- **Email Normalization**: All user emails are normalized (`strip().lower()`).
- **Generic Error Responses**: Authentication failures return generic `HTTP 401` `{"code": "INVALID_CREDENTIALS", "message": "Hatalı e-posta adresi veya şifre."}`.
- **Account Lockout Policy**: After 5 failed attempts (`AUTH_MAX_FAILED_ATTEMPTS`), user accounts are locked for 15 minutes (`AUTH_LOCKOUT_MINUTES`).
- **Password Reset**: Tokens are generated as 32-byte hex strings. Only the SHA-256 hash `token_hash` is stored in DB. Plaintext tokens are NEVER logged in audit events.
- **Deterministic Token Revocation**: JWT validation compares `payload.auth_version` against `user.auth_version`. Password resets increment `user.auth_version`, instantly invalidating active sessions.

## 2. Rate Limiting & Abuse Protection
- Centralized rate limiting covers `POST /auth/login`, `POST /auth/password-reset-request`, `POST /auth/password-reset-confirm`, and `POST /admin/invitations/accept`.

## 3. Tenant Isolation & IDOR Protection
- All tenant mutations enforce `clinic_id` checking. Cross-clinic resource requests return `403 Forbidden` or `404 Not Found`.
- Account unlock endpoint `/admin/settings/security/unlock-user/{user_id}` strictly verifies `target_user.clinic_id == current_admin.clinic_id`.

## 4. Role Boundaries & Clinical Privacy
- `PATIENT` users can only read their own patient-facing data where `patient_visible == True`.
- `PLATFORM_ADMIN` users manage tenant lifecycle and aggregate SaaS metrics, but are strictly blocked from reading patient clinical records (notes, X-rays, prescriptions, anamnesis, consents).

## 5. File Upload & Anti-Malware Security
- Upload size limits (`MAX_UPLOAD_SIZE_MB = 15`).
- Extension and MIME whitelist.
- Magic bytes inspection (`%PDF-`, `\xFF\xD8\xFF`, `\x89PNG`, `DICM`) prevents MIME spoofing.
- Storage keys use `uuid4` generated identifiers (`clinic/{clinic_id}/patient/{patient_id}/{uuid}`).
- `NoOpFileSecurityScanner` is forbidden in production (`APP_ENV=production`).

## 6. Sensitive Data & Audit Integrity
- Log filter `SensitiveDataFilter` redacts passwords, JWTs, authorization headers, and reset tokens from logs.
- Audit logs are strictly read-only and immutable.
