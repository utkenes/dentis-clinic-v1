from typing import Any, List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, mevcut_doktor_getir
from app.models.user import User
from app.models.doctor import Doctor
from app.models.clinical_document import DocumentType
from app.schemas.phase13 import (
    ClinicalDocumentResponse,
    ClinicalDocumentUpdate,
    PatientConsentAssign,
    PatientConsentResponse,
    TimelineEvent,
)
from app.services import document_service, consent_service, timeline_service

router = APIRouter()


@router.post("/patients/{patient_id}/documents", response_model=ClinicalDocumentResponse)
async def doktor_hasta_belgesi_yukle(
    patient_id: int,
    file: UploadFile = File(...),
    document_type: DocumentType = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    appointment_id: Optional[int] = Form(None),
    patient_visible: bool = Form(False),  # Default False per directive
    tooth_number: Optional[str] = Form(None),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktor veya klinik personeli hastaya yeni klinik belge / röntgen yükler.
    SHA-256 doğrulama kodu hesaplanır ve saklanır.
    """
    file_bytes = await file.read()
    filename = file.filename or "uploaded_file"
    mime_type = file.content_type or "application/octet-stream"

    # Try resolving linked doctor profile if available
    doctor = db.query(Doctor).filter(Doctor.user_id == mevcut_kullanici.id, Doctor.clinic_id == mevcut_kullanici.clinic_id).first()

    return document_service.upload_clinical_document(
        db=db,
        actor_user=mevcut_kullanici,
        patient_id=patient_id,
        file_bytes=file_bytes,
        filename=filename,
        mime_type=mime_type,
        document_type=document_type,
        title=title,
        description=description,
        appointment_id=appointment_id,
        doctor_id=doctor.id if doctor else None,
        patient_visible=str(patient_visible).lower() in ("true", "1"),

        tooth_number=tooth_number,
    )


@router.get("/patients/{patient_id}/documents", response_model=List[ClinicalDocumentResponse])
def doktor_hasta_belgelerini_listele(
    patient_id: int,
    document_type: Optional[str] = None,
    appointment_id: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktor için hastanın tüm belgelerini (gizli/açık) listeler.
    """
    return document_service.get_patient_documents(
        db=db,
        request_user=mevcut_kullanici,
        target_patient_id=patient_id,
        document_type=document_type,
        appointment_id=appointment_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/patients/{patient_id}/timeline", response_model=List[TimelineEvent])
def doktor_hasta_zaman_tuneli_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hastanın randevuları, anamnezleri, belgeleri, tedavileri ve onam formlarından oluşan birleşik zaman tünelini getirir.
    """
    return timeline_service.get_patient_timeline(
        db=db, request_user=mevcut_kullanici, patient_id=patient_id
    )


@router.patch("/documents/{document_id}", response_model=ClinicalDocumentResponse)
def doktor_belge_metaverisini_guncelle(
    document_id: int,
    update_data: ClinicalDocumentUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktor belge başlığını, açıklamasını, hasta görünürlüğünü veya diş numarasını günceller.
    """
    return document_service.update_document_metadata(
        db=db, actor_user=mevcut_kullanici, document_id=document_id, update_data=update_data
    )


@router.delete("/documents/{document_id}")
def doktor_belge_sil(
    document_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Belgeyi mantıksal olarak siler (soft-delete).
    """
    success = document_service.soft_delete_document(
        db=db, actor_user=mevcut_kullanici, document_id=document_id
    )
    return {"message": "Belge başarıyla silindi.", "success": success}


@router.post("/patients/{patient_id}/consents/assign", response_model=PatientConsentResponse)
def doktor_hastaya_riza_formu_atama(
    patient_id: int,
    data: PatientConsentAssign,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktor veya admin bir rıza formu şablonunu hastanın onayına sunar.
    """
    return consent_service.assign_consent_to_patient(
        db=db, actor_user=mevcut_kullanici, patient_id=patient_id, data=data
    )
