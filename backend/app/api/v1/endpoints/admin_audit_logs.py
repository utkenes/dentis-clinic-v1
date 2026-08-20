"""
Yönetim Denetim İzi (Audit Log) API Uç Noktası.

Bu modül /admin/audit-logs uç noktasını yönetir (Sadece Admin erişebilir).
"""

from typing import List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.models.audit_log import AuditLog
from app.schemas.audit_log import AuditLogResponse

router = APIRouter()


@router.get("", response_model=List[AuditLogResponse])
def denetim_izlerini_listele(
    action: Optional[str] = Query(None, description="Eylem filtresi (örn: APPOINTMENT_STATUS_UPDATE)"),
    entity_type: Optional[str] = Query(None, description="Varlık türü filtresi (örn: appointment, doctor)"),
    actor_user_id: Optional[int] = Query(None, description="Eylemi yapan kullanıcı ID"),
    date_from: Optional[datetime] = Query(None, description="Başlangıç tarihi"),
    date_to: Optional[datetime] = Query(None, description="Bitiş tarihi"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Kliniğe ait denetim izlerini listeler.
    Multi-tenant izolasyonu: Sadece admin kullanıcısının kliniğine ait loglar döner.
    """
    query = db.query(AuditLog).filter(AuditLog.clinic_id == mevcut_admin.clinic_id)

    if action:
        query = query.filter(AuditLog.action == action)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if actor_user_id:
        query = query.filter(AuditLog.actor_user_id == actor_user_id)
    if date_from:
        query = query.filter(AuditLog.created_at >= date_from)
    if date_to:
        query = query.filter(AuditLog.created_at <= date_to)

    return query.order_by(AuditLog.created_at.desc()).all()
