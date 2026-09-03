import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.models.security import PasswordResetToken
from app.core.config import settings
from app.core.security import sifre_hashle, validate_password_strength, hash_token
from app.services import audit_service


def request_password_reset(
    db: Session, email: str, request_ip: Optional[str] = None
) -> Dict[str, Any]:
    """
    Şifre sıfırlama talebi oluşturur.
    
    Güvenlik İkilemi / Kuralları:
    1. Kullanıcı e-postası normalize edilir.
    2. Plaintext token veritabanına veya audit log'larına KESİNLİKLE yazılmaz; yalnızca SHA-256 hash'i saklanır.
    3. Kullanıcının varlığı dışarıya sızdırılmaz (Generic response).
    """
    clean_email = email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()

    dev_token: Optional[str] = None

    if user and user.is_active:
        # Generate 32-byte cryptographically secure random token
        raw_token = secrets.token_hex(32)
        token_hash_str = hash_token(raw_token)

        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS
        )

        reset_token_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash_str,
            expires_at=expires_at,
            request_ip_hash=hash_token(request_ip) if request_ip else None,
        )
        db.add(reset_token_record)
        db.flush()

        # Audit Log: Absolutely NO plaintext token is written to audit logs!
        audit_service.log_audit(
            db=db,
            clinic_id=user.clinic_id or 1,
            actor_user=user,
            action="PASSWORD_RESET_REQUESTED",
            entity_type="password_reset_token",
            entity_id=reset_token_record.id,
            new_values={
                "user_id": user.id,
                "token_id": reset_token_record.id,
                "expires_at": expires_at.isoformat(),
            },
        )
        db.commit()

        if settings.ENVIRONMENT.lower() in ("development", "test"):
            dev_token = raw_token

    return {
        "code": "PASSWORD_RESET_REQUESTED",
        "message": "Eğer sistemde kayıtlı aktif bir hesap mevcutsa şifre sıfırlama talimatları gönderilmiştir.",
        "dev_token": dev_token,
    }


def reset_password_with_token(
    db: Session, token: str, new_password: str
) -> Dict[str, Any]:
    """
    Plaintext token hash'lenerek doğrulanır.
    Şifre güncellenir ve kullanıcı `auth_version` değeri artırılarak tüm aktif JWT oturumları deterministik olarak iptal edilir.
    """
    validate_password_strength(new_password)

    token_hash_str = hash_token(token.strip())
    token_record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash_str)
        .first()
    )

    now_utc = datetime.now(timezone.utc)

    if not token_record or token_record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PASSWORD_RESET_INVALID: Şifre sıfırlama bağlantısı geçersiz veya daha önce kullanılmış.",
        )

    expires_at_aware = token_record.expires_at.replace(tzinfo=timezone.utc) if (token_record.expires_at and token_record.expires_at.tzinfo is None) else token_record.expires_at
    if expires_at_aware < now_utc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PASSWORD_RESET_EXPIRED: Şifre sıfırlama bağlantısının süresi dolmuş.",
        )


    user = db.query(User).filter(User.id == token_record.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PASSWORD_RESET_INVALID: Bağlı kullanıcı bulunamadı veya pasif durumda.",
        )

    # Update password and increment auth_version to invalidate existing sessions
    user.password_hash = sifre_hashle(new_password)
    user.auth_version += 1
    user.failed_login_count = 0
    user.locked_until = None

    token_record.used_at = now_utc

    audit_service.log_audit(
        db=db,
        clinic_id=user.clinic_id or 1,
        actor_user=user,
        action="PASSWORD_RESET_COMPLETED",
        entity_type="user",
        entity_id=user.id,
        new_values={"user_id": user.id, "new_auth_version": user.auth_version},
    )

    db.commit()
    return {
        "code": "PASSWORD_RESET_SUCCESS",
        "message": "Şifreniz başarıyla güncellendi. Lütfen yeni şifrenizle giriş yapınız.",
    }
