from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, hasta_erisimini_dogrula

from app.models.user import User, UserRole
from app.models.patient_attachment import PatientAttachment, AttachmentCategory
from app.schemas.patient_attachment import PatientAttachmentResponse
from app.services.storage_service import storage_provider
from app.services import audit_service

router = APIRouter()


@router.post("/{patient_id}/attachments", response_model=PatientAttachmentResponse, status_code=status.HTTP_201_CREATED)
def hasta_dosya_yukle(
    patient_id: int,
    category: AttachmentCategory = Form(AttachmentCategory.OTHER),
    notes: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),

) -> Any:
    """
    Hastaya ait tıbbi belge/dosya (Röntgen, fotoğraf, rapor vb.) yükler.
    Kullanıcı rol doğrulaması ve tenant izolasyonu uygulanır.
    """
    hasta_erisimini_dogrula(patient_id, db, current_user)
    clinic_id = current_user.clinic_id
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kliniğe atanmamış kullanıcı.")

    orig_filename, storage_key, size_bytes, mime_type = storage_provider.save_file(
        clinic_id=clinic_id,
        patient_id=patient_id,
        upload_file=file
    )

    attachment = PatientAttachment(
        clinic_id=clinic_id,
        patient_id=patient_id,
        uploaded_by_user_id=current_user.id,
        category=category,
        original_filename=orig_filename,
        storage_key=storage_key,
        mime_type=mime_type,
        size_bytes=size_bytes,
        notes=notes.strip() if notes else None,
    )
    db.add(attachment)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="PATIENT_ATTACHMENT_UPLOADED",
        entity_type="patient_attachment",
        entity_id=attachment.id,
        new_values={"filename": orig_filename, "category": category.value, "size_bytes": size_bytes}
    )

    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/{patient_id}/attachments", response_model=List[PatientAttachmentResponse])
def hasta_dosyalarini_listele(
    patient_id: int,
    category: Optional[AttachmentCategory] = None,
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),

) -> Any:
    """
    Hastaya ait dosyaları listeler.
    """
    hasta_erisimini_dogrula(patient_id, db, current_user)
    query = db.query(PatientAttachment).filter(
        PatientAttachment.clinic_id == current_user.clinic_id,
        PatientAttachment.patient_id == patient_id,
    )
    if category:
        query = query.filter(PatientAttachment.category == category)
    return query.order_by(PatientAttachment.created_at.desc()).all()


@router.get("/{patient_id}/attachments/{attachment_id}/download")
def hasta_dosya_indir(
    patient_id: int,
    attachment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),

) -> Any:
    """
    Hastaya ait yüklenmiş dosyayı güvenli bir şekilde indirir.
    """
    hasta_erisimini_dogrula(patient_id, db, current_user)
    att = db.query(PatientAttachment).filter(
        PatientAttachment.id == attachment_id,
        PatientAttachment.clinic_id == current_user.clinic_id,
        PatientAttachment.patient_id == patient_id,
    ).first()

    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ek dosya bulunamadı.")

    file_path = storage_provider.get_file_path(att.storage_key)
    return FileResponse(
        path=file_path,
        media_type=att.mime_type,
        filename=att.original_filename,
    )


@router.delete("/{patient_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def hasta_dosya_sil(
    patient_id: int,
    attachment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),

) -> None:
    """
    Hastaya ait yüklenmiş ek dosyayı siler. (Sadece ADMIN, STAFF veya kendi yükleyen Doktor).
    """
    hasta_erisimini_dogrula(patient_id, db, current_user)
    att = db.query(PatientAttachment).filter(
        PatientAttachment.id == attachment_id,
        PatientAttachment.clinic_id == current_user.clinic_id,
        PatientAttachment.patient_id == patient_id,
    ).first()

    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ek dosya bulunamadı.")

    if current_user.role == UserRole.DOCTOR and att.uploaded_by_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu dosyayı silme yetkiniz yok.")

    storage_provider.delete_file(att.storage_key)
    db.delete(att)

    audit_service.log_audit(
        db=db,
        clinic_id=current_user.clinic_id,
        actor_user=current_user,
        action="PATIENT_ATTACHMENT_DELETED",
        entity_type="patient_attachment",
        entity_id=attachment_id,
        old_values={"filename": att.original_filename}
    )

    db.commit()
