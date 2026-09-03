from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.models.communication import CommunicationAutomationRule
from app.schemas.communication import (
    CommunicationAutomationRuleResponse,
    CommunicationAutomationRuleCreate,
    CommunicationAutomationRuleUpdate,
)
from app.services import audit_service

router = APIRouter()


@router.get("/communications", response_model=List[CommunicationAutomationRuleResponse])
def iletisim_otomasyon_kurallarini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik iletişim otomasyon kurallarını (24h/2h randevu hatırlatma, recall, vb.) getirir.
    """
    return db.query(CommunicationAutomationRule).filter(CommunicationAutomationRule.clinic_id == mevcut_admin.clinic_id).all()


@router.post("/communications", response_model=CommunicationAutomationRuleResponse, status_code=status.HTTP_201_CREATED)
def yeni_otomasyon_kurali_olustur(
    rule_data: CommunicationAutomationRuleCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Yeni iletişim otomasyon kuralı ekler.
    """
    kural = CommunicationAutomationRule(
        clinic_id=mevcut_admin.clinic_id,
        event_type=rule_data.event_type.value,
        channel=rule_data.channel.value,
        template_id=rule_data.template_id,
        offset_minutes=rule_data.offset_minutes,
        is_active=rule_data.is_active,
    )
    db.add(kural)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="COMMUNICATION_AUTOMATION_CHANGED",
        entity_type="communication_automation_rule",
        entity_id=kural.id,
        new_values={"event_type": kural.event_type, "offset_minutes": kural.offset_minutes},
    )

    db.commit()
    db.refresh(kural)
    return kural
