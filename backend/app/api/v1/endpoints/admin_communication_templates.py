from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir, mevcut_personel_getir
from app.models.user import User
from app.models.communication import CommunicationTemplate
from app.schemas.communication import (
    CommunicationTemplateResponse,
    CommunicationTemplateCreate,
    CommunicationTemplateUpdate,
    CommunicationTemplatePreviewRequest,
)
from app.services.communication_template_service import validate_and_render_template
from app.services import audit_service

router = APIRouter()


@router.get("", response_model=List[CommunicationTemplateResponse])
def iletisim_sablonlarini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Sistem varsayılan şablonları ve kliniğe özel özelleştirilmiş şablonları listeler.
    """
    templates = (
        db.query(CommunicationTemplate)
        .filter(
            (CommunicationTemplate.clinic_id == mevcut_personel.clinic_id)
            | (CommunicationTemplate.is_system == True)
        )
        .all()
    )
    return templates


@router.post("", response_model=CommunicationTemplateResponse, status_code=status.HTTP_201_CREATED)
def yeni_iletisim_sablonu_olustur(
    template_data: CommunicationTemplateCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik bazlı yeni iletişim şablonu veya varsayılan şablon ezmesi (override) oluşturur.
    Şablon değişkenleri izin verilen allowlist üzerinden doğrulanır.
    """
    validate_and_render_template(template_data.body, {})

    yeni_sablon = CommunicationTemplate(
        clinic_id=mevcut_admin.clinic_id,
        code=template_data.code.strip(),
        channel=template_data.channel.value,
        event_type=template_data.event_type.strip(),
        name=template_data.name.strip(),
        subject=template_data.subject.strip() if template_data.subject else None,
        body=template_data.body,
        is_active=template_data.is_active,
        is_system=False,
    )
    db.add(yeni_sablon)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="COMMUNICATION_TEMPLATE_CREATED",
        entity_type="communication_template",
        entity_id=yeni_sablon.id,
        new_values={"code": yeni_sablon.code, "name": yeni_sablon.name},
    )

    db.commit()
    db.refresh(yeni_sablon)
    return yeni_sablon


@router.post("/preview")
def iletisim_sablonu_onizleme(
    request: CommunicationTemplatePreviewRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Şablonun örnek bağlam ile güvenli önizlemesini (preview) oluşturur.
    Bilinmeyen bir değişken verilirse kontrollü doğrulama hatası fırlatır.
    """
    body_text = request.body

    if not body_text and request.template_id:
        template = db.query(CommunicationTemplate).filter(CommunicationTemplate.id == request.template_id).first()
        if template:
            body_text = template.body

    if not body_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Önizlenecek şablon içeriği bulunamadı.")

    sample_ctx = request.sample_context or {
        "patient_name": "Ahmet Yılmaz",
        "doctor_name": "Dr. Mehmet Kaya",
        "appointment_date": "15.10.2026",
        "appointment_time": "14:30",
        "clinic_name": "Dentis Klinik Ankara",
        "recall_date": "01.11.2026",
        "instruction_title": "Çekim Sonrası Bakım",
    }

    rendered_text = validate_and_render_template(body_text, sample_ctx)

    return {
        "preview_mode": True,
        "sample_context": sample_ctx,
        "rendered_body": rendered_text,
    }
