"""
AI Radyoloji (Diş Çürük & Lezyon Tespiti) ve Hasta Profili Duyarlı
Muayene Öncesi/Sonrası Klinik Asistan Uç Noktaları.
"""

import base64
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_user_clinic_id,
    hasta_erisimini_dogrula,
    mevcut_kullaniciyi_getir,
    mevcut_personel_veya_doktor_getir,
)
from app.db.session import veritabani_oturumu_al
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.ai_clinical import (
    ApplyDetectionToOdontogramRequest,
    CariesAnalysisResponse,
    ClinicalAssistantMessageRequest,
    ClinicalAssistantResponse,
    PatientClinicalContextSummary,
    SampleRadiographPreset,
)
from app.schemas.clinical import ToothFindingCreate, ToothFindingResponse
from app.services import clinical_service
from app.services.ai_caries_service import (
    analyze_dental_image,
    generate_sample_radiograph_bytes,
    get_sample_radiograph_presets,
)
from app.services.ai_clinical_assistant_service import (
    build_patient_clinical_context,
    evaluate_clinical_assistant_turn,
)

router = APIRouter()

MAX_IMAGE_BYTES = 12 * 1024 * 1024  # 12 MB


def _resolve_patient_for_user(
    db: Session, current_user: User, patient_id: Optional[int] = None
) -> Patient:
    if current_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
        if not patient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Kullanıcıya bağlı hasta profili bulunamadı.",
            )
        if patient_id is not None and patient_id != patient.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Başka bir hastanın klinik asistanına erişemezsiniz.",
            )
        return patient

    if patient_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Personel veya doktor çağrılarında patient_id parametresi zorunludur.",
        )
    return hasta_erisimini_dogrula(patient_id, db, current_user)


@router.get("/radiology/presets", response_model=List[SampleRadiographPreset])
def ornek_rontgen_senaryolarini_listele(
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Klinik demo ve kalibrasyon için yerleşik örnek dental röntgen senaryolarını döndürür.
    """
    return get_sample_radiograph_presets()


@router.post("/radiology/analyze-preset/{preset_id}", response_model=Dict[str, Any])
def ornek_rontgen_analiz_et(
    preset_id: str,
    sensitivity: float = Query(0.5, ge=0.1, le=0.9),
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Seçilen örnek röntgen senaryosunu üretip gerçek CLAHE + Morfolojik Black-Hat
    çürük tespit boru hattından geçirir.
    """
    raw_bytes = generate_sample_radiograph_bytes(preset_id)
    raw_b64 = base64.b64encode(raw_bytes).decode("ascii")
    analysis = analyze_dental_image(raw_bytes, sensitivity=sensitivity)
    return {
        "preset_id": preset_id,
        "raw_image_data_url": f"data:image/png;base64,{raw_b64}",
        "analysis": analysis,
    }


@router.post("/radiology/analyze", response_model=CariesAnalysisResponse)
async def rontgen_veya_dis_goruntusu_analiz_et(
    file: UploadFile = File(..., description="Dental X-Ray röntgen veya ağız içi fotoğraf (PNG/JPEG/WebP)"),
    hint_tooth_number: Optional[int] = Form(None),
    sensitivity: float = Form(0.5),
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Yüklenen dental görüntü üzerinde CLAHE kontrast güçlendirme, morfolojik radyolüsensi
    segmentasyonu ve NMS çürük/restorasyon tespiti çalıştırır.
    """
    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Boş dosya yüklendi.",
        )
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Görüntü boyutu 12 MB sınırını aşıyor.",
        )

    try:
        return analyze_dental_image(
            image_bytes=content,
            hint_tooth_number=hint_tooth_number,
            sensitivity=sensitivity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/patients/{patient_id}/apply-finding",
    response_model=ToothFindingResponse,
    status_code=status.HTTP_201_CREATED,
)
def ai_bulgusunu_odontograma_aktar(
    patient_id: int,
    payload: ApplyDetectionToOdontogramRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    """
    Doktor tarafından onaylanan AI çürük/restorasyon bulgusunu doğrudan hastanın
    FDI Odontogram şemasına (ToothFinding) işler.
    """
    hasta = hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    clinic_id = get_user_clinic_id(mevcut_personel, db) or hasta.clinic_id

    conf_txt = (
        f" (%{int(payload.confidence * 100)} güven)"
        if payload.confidence is not None
        else ""
    )
    sev_txt = f" [{payload.severity_label_tr}]" if payload.severity_label_tr else ""
    proc_txt = f" Öneri: {payload.recommended_procedure}." if payload.recommended_procedure else ""
    auto_note = (
        payload.notes
        or f"AI Radyoloji Onaylı Bulgu{conf_txt}{sev_txt}.{proc_txt}".strip()
    )

    finding_in = ToothFindingCreate(
        tooth_number=payload.tooth_number,
        finding_type=payload.finding_type,
        surface=payload.surface,
        notes=auto_note,
    )
    return clinical_service.create_tooth_finding(
        db=db,
        clinic_id=clinic_id,
        patient_id=patient_id,
        finding_in=finding_in,
        actor_user=mevcut_personel,
    )


@router.get("/patient/clinical-context", response_model=PatientClinicalContextSummary)
def hasta_klinik_baglam_ozetini_getir(
    patient_id: Optional[int] = Query(None),
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Muayene öncesi/sonrası AI asistanın hastayı tanıması için Odontogram, son işlemler,
    reçete ve alerji özetini döndürür.
    """
    patient = _resolve_patient_for_user(db, current_user, patient_id)
    return build_patient_clinical_context(db, patient)


@router.post("/patient/assistant", response_model=ClinicalAssistantResponse)
def hasta_klinik_asistan_yaniti_uret(
    payload: ClinicalAssistantMessageRequest,
    patient_id: Optional[int] = Query(None),
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Muayene öncesi (PRE_VISIT) semptom/röntgen triyaj skoru veya
    muayene sonrası (POST_VISIT) hasta profili duyarlı bakım yanıtı üretir.
    """
    patient = _resolve_patient_for_user(db, current_user, patient_id)
    return evaluate_clinical_assistant_turn(db, patient, payload)
