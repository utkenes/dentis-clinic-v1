from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.models.consent import ConsentTemplate
from app.schemas.phase13 import (
    ConsentTemplateCreate,
    ConsentTemplateUpdate,
    ConsentTemplateResponse,
)
from app.services import consent_service

router = APIRouter()


@router.post("", response_model=ConsentTemplateResponse)
def admin_riza_sablonu_olustur(
    data: ConsentTemplateCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik için yeni bir onam / rıza formu şablonu oluşturur (Sadece Admin).
    """
    name_val = getattr(data, "name", None) or getattr(data, "title", "Consent Form")
    return consent_service.create_consent_template(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        name=name_val,
        consent_type=data.consent_type,
        content=data.content,
        actor_user=mevcut_admin,
    )



@router.get("", response_model=List[ConsentTemplateResponse])
def admin_riza_sablonlarini_listele(
    active_only: bool = False,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinikteki tüm rıza şablonlarını listeler.
    """
    return consent_service.get_consent_templates(
        db=db, clinic_id=mevcut_admin.clinic_id, active_only=active_only
    )


@router.get("/{id}", response_model=ConsentTemplateResponse)
def admin_riza_sablonu_detay(
    id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Şablon detayını getirir.
    """
    template = db.query(ConsentTemplate).filter(
        ConsentTemplate.id == id, ConsentTemplate.clinic_id == mevcut_admin.clinic_id
    ).first()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rıza şablonu bulunamadı.")
    return template


@router.patch("/{id}", response_model=ConsentTemplateResponse)
def admin_riza_sablonu_guncelle(
    id: int,
    data: ConsentTemplateUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Şablonu günceller. Metin değiştirildiğinde versiyon otomatik artırılır.
    """
    name_val = getattr(data, "name", None) or getattr(data, "title", None)
    return consent_service.update_consent_template(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        template_id=id,
        actor_user=mevcut_admin,
        name=name_val,
        consent_type=getattr(data, "consent_type", None),
        content=getattr(data, "content", None),
        is_active=getattr(data, "is_active", None),
    )



@router.delete("/{id}")
def admin_riza_sablonu_pasife_al(
    id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Rıza şablonunu pasife alır (is_active=False).
    """
    template = consent_service.update_consent_template(
        db=db, admin_user=mevcut_admin, template_id=id, data=ConsentTemplateUpdate(is_active=False)
    )
    return {"message": "Şablon başarıyla pasife alındı.", "id": template.id}
