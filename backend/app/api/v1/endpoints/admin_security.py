from typing import Any, List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir, mevcut_kullaniciyi_getir
from app.models.user import User
from app.models.audit_log import AuditLog
from app.services import audit_service

router = APIRouter()


@router.get("/security")
def admin_guvenlik_ozetini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik sahipleri (CLINIC_OWNER) ve adminler için güvenlik durum özeti:
    - Kilitli hesaplar
    - Aktif kullanıcılar
    - Son güvenlik olayları (Login threshold, lockout vb.)
    """
    clinic_id = mevcut_admin.clinic_id
    now_utc = datetime.now(timezone.utc)

    users = db.query(User).filter(User.clinic_id == clinic_id).all()
    locked_users = [
        {
            "id": u.id,
            "email": u.email,
            "role": u.role.value,
            "failed_login_count": u.failed_login_count,
            "locked_until": u.locked_until.isoformat() if u.locked_until else None,
            "last_failed_login_at": u.last_failed_login_at.isoformat() if u.last_failed_login_at else None,
        }
        for u in users
        if u.locked_until and u.locked_until > now_utc
    ]

    security_audits = (
        db.query(AuditLog)
        .filter(
            AuditLog.clinic_id == clinic_id,
            AuditLog.action.in_([
                "LOGIN_SUCCESS",
                "LOGIN_FAILURE_THRESHOLD_REACHED",
                "PASSWORD_RESET_REQUESTED",
                "PASSWORD_RESET_COMPLETED",
                "USER_UNLOCKED",
            ]),
        )
        .order_by(AuditLog.created_at.desc())
        .limit(20)
        .all()
    )

    return {
        "clinic_id": clinic_id,
        "total_users": len(users),
        "locked_users_count": len(locked_users),
        "locked_users": locked_users,
        "recent_security_events": [
            {
                "id": a.id,
                "action": a.action,
                "actor_id": a.actor_user_id,
                "created_at": a.created_at.isoformat(),
            }
            for a in security_audits
        ],
    }


@router.post("/security/unlock-user/{user_id}")
def admin_kullanici_kilidini_kaldir(
    user_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Kilitli kullanıcı hesabını manuel olarak açar.
    
    Tenant İzolasyonu Denetimi:
    Target user strictly must belong to current_admin.clinic_id.
    Cross-clinic unlock attempts return 403 Forbidden.
    """
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanıcı bulunamadı.",
        )

    if target_user.clinic_id != mevcut_admin.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait kullanıcının hesabını açma yetkiniz yoktur.",
        )

    target_user.failed_login_count = 0
    target_user.locked_until = None
    target_user.auth_version += 1

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="USER_UNLOCKED",
        entity_type="user",
        entity_id=target_user.id,
        new_values={"unlocked_user_id": target_user.id},
    )

    db.commit()
    return {
        "code": "USER_UNLOCKED",
        "message": f"Kullanıcı ({target_user.email}) hesabı kilit açma işlemi başarılı.",
    }
