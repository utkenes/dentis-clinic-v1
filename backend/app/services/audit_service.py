"""
Klinik Denetim İzi (Audit Log) Servisi.

Bu modül önemli klinik operasyonlarını (randevu durumu değişiklikleri, doktor/hizmet/çalışma planı/izin/ayar değişiklikleri)
aynı veritabanı işlemi (transaction) içerisinde atomik olarak kaydeder.
"""

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from app.models.user import User

SENSITIVE_KEYS = {"password", "password_hash", "token", "secret", "access_token", "authorization"}


def _redact_dict(data: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not data:
        return data
    redacted = {}
    for key, value in data.items():
        if any(sens in key.lower() for sens in SENSITIVE_KEYS):
            redacted[key] = "***REDACTED***"
        elif isinstance(value, dict):
            redacted[key] = _redact_dict(value)
        else:
            redacted[key] = value
    return redacted


def log_audit(
    db: Session,
    clinic_id: int,
    actor_user: Optional[User],
    action: str,
    entity_type: str,
    entity_id: int,
    old_values: Optional[Dict[str, Any]] = None,
    new_values: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """
    Denetim kaydını mevcut veritabanı oturumuna ekler.
    db.commit() çağrılmaz; böylece ana iş mantığı veritabanı işlemi ile tam atomik kalır.
    """
    actor_id = actor_user.id if actor_user else None
    actor_role = actor_user.role.value if actor_user else "SYSTEM"

    audit_entry = AuditLog(
        clinic_id=clinic_id,
        actor_user_id=actor_id,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=_redact_dict(old_values),
        new_values=_redact_dict(new_values),
    )
    db.add(audit_entry)
    return audit_entry
