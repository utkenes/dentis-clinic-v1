"""
AI Radyoloji (Diş Çürük & Lezyon Tespiti), Otomatik Sıralı Tedavi Planı Sentezleyici
ve Kalıcı Hasta Triyaj Kayıtları Uç Noktaları (Phase 20 & Phase 21).
"""

import base64
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import (
    get_user_clinic_id,
    hasta_erisimini_dogrula,
    mevcut_kullaniciyi_getir,
    mevcut_personel_veya_doktor_getir,
)
from app.db.session import veritabani_oturumu_al
from app.models.ai_triage import AiTriageLog
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.ai_clinical import (
    AiTriageLogResponse,
    ApplyDetectionToOdontogramRequest,
    CariesAnalysisResponse,
    CariesBenchmarkReport,
    ClinicalAssistantMessageRequest,
    ClinicalAssistantResponse,
    GenerateAiTreatmentPlanRequest,
    GenerateAiTreatmentPlanResponse,
    PatientClinicalContextSummary,
    SampleRadiographPreset,
)
from app.schemas.clinical import ToothFindingCreate, ToothFindingResponse
from app.services import clinical_service
from app.services.ai_caries_service import (
    analyze_dental_image,
    evaluate_caries_detector_benchmark,
    generate_sample_radiograph_bytes,
    get_sample_radiograph_presets,
)
from app.services.ai_clinical_assistant_service import (
    build_patient_clinical_context,
    evaluate_clinical_assistant_turn,
)
from app.services.ai_treatment_planner_service import synthesize_ai_treatment_plan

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


def _serialize_triage_log(row: AiTriageLog) -> AiTriageLogResponse:
    try:
        red_flags = json.loads(row.red_flags_json) if row.red_flags_json else []
    except Exception:
        red_flags = []
    try:
        conds = json.loads(row.probable_conditions_json) if row.probable_conditions_json else []
    except Exception:
        conds = []

    return AiTriageLogResponse(
        id=row.id,
        clinic_id=row.clinic_id,
        patient_id=row.patient_id,
        mode=row.mode,
        patient_message=row.patient_message,
        pain_scale=row.pain_scale,
        urgency_score=row.urgency_score,
        triage_level=row.triage_level,
        triage_badge_tr=row.triage_badge_tr,
        recommended_department=row.recommended_department,
        assistant_reply_tr=row.assistant_reply_tr,
        red_flag_alerts=red_flags,
        probable_conditions=conds,
        attached_caries_count=row.attached_caries_count,
        is_reviewed_by_doctor=row.is_reviewed_by_doctor,
        created_at=row.created_at.isoformat() if row.created_at else "",
    )


@router.get("/radiology/presets", response_model=List[SampleRadiographPreset])
def ornek_rontgen_senaryolarini_listele(
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    return get_sample_radiograph_presets()


@router.get("/radiology/benchmark", response_model=CariesBenchmarkReport)
def dis_curuk_algoritma_basarim_raporu(
    iou_threshold: float = Query(0.35, ge=0.2, le=0.75),
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Watershed + Gabor + CLAHE + Black-Hat + NMS çürük tespit motorunu Ground-Truth
    fantom veri kümesi üzerinde çalıştırıp Precision, Recall, F1 ve mIoU döndürür.
    """
    return evaluate_caries_detector_benchmark(iou_threshold=iou_threshold)


@router.post("/radiology/analyze-preset/{preset_id}", response_model=Dict[str, Any])
def ornek_rontgen_analiz_et(
    preset_id: str,
    sensitivity: float = Query(0.5, ge=0.1, le=0.9),
    _: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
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


@router.post(
    "/patients/{patient_id}/generate-treatment-plan",
    response_model=GenerateAiTreatmentPlanResponse,
    status_code=status.HTTP_201_CREATED,
)
def ai_bulgularindan_otomatik_tedavi_plani_olustur(
    patient_id: int,
    payload: GenerateAiTreatmentPlanRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    """
    Tespit edilen çoklu çürük lezyonlarını klinik aciliyet puanına göre sıralayarak
    (Faz I Endodonti -> Faz II Restoratif -> Faz III Koruyucu) otomatik Tedavi Planı
    ve Odontogram kaydı sentezler.
    """
    hasta = hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    clinic_id = get_user_clinic_id(mevcut_personel, db) or hasta.clinic_id
    return synthesize_ai_treatment_plan(
        db=db,
        clinic_id=clinic_id,
        patient_id=patient_id,
        payload=payload,
        actor_user=mevcut_personel,
    )


@router.get("/patient/clinical-context", response_model=PatientClinicalContextSummary)
def hasta_klinik_baglam_ozetini_getir(
    patient_id: Optional[int] = Query(None),
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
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
    Muayene öncesi/sonrası triyaj yanıtını üretir ve doktorun hasta dosyasında
    görebilmesi için AiTriageLog tablosuna kalıcı olarak kaydeder.
    """
    patient = _resolve_patient_for_user(db, current_user, patient_id)
    result = evaluate_clinical_assistant_turn(db, patient, payload)

    log_entry = AiTriageLog(
        clinic_id=patient.clinic_id,
        patient_id=patient.id,
        created_by_user_id=current_user.id,
        mode=result.mode,
        patient_message=payload.message,
        pain_scale=payload.pain_scale,
        urgency_score=result.urgency_score,
        triage_level=result.triage_level,
        triage_badge_tr=result.triage_badge_tr,
        recommended_department=result.recommended_department,
        assistant_reply_tr=result.assistant_reply_tr,
        red_flags_json=json.dumps(result.red_flag_alerts, ensure_ascii=False),
        probable_conditions_json=json.dumps(
            [f"{c.condition_name} (%{c.probability_percent})" for c in result.probable_conditions],
            ensure_ascii=False,
        ),
        attached_caries_count=payload.attached_caries_count,
    )
    db.add(log_entry)
    db.commit()

    return result


@router.get("/patients/{patient_id}/triage-logs", response_model=List[AiTriageLogResponse])
def hasta_ai_triyaj_gecmisini_listele(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    current_user: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hastanın geçmiş AI ön-muayene / bakım triyaj kayıtlarını listeler (Doktor, Personel veya hastanın kendisi).
    """
    hasta = hasta_erisimini_dogrula(patient_id, db, current_user)
    rows = (
        db.query(AiTriageLog)
        .filter(
            AiTriageLog.clinic_id == hasta.clinic_id,
            AiTriageLog.patient_id == hasta.id,
        )
        .order_by(desc(AiTriageLog.created_at), desc(AiTriageLog.id))
        .limit(25)
        .all()
    )
    return [_serialize_triage_log(r) for r in rows]


@router.patch("/triage-logs/{log_id}/review", response_model=AiTriageLogResponse)
def hasta_triyaj_kaydini_incelendi_isaretle(
    log_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    """
    Doktor veya klinik personelinin hastanın AI triyaj bildirimini incelediğini işaretler.
    """
    row = db.query(AiTriageLog).filter(AiTriageLog.id == log_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Triyaj kaydı bulunamadı.")
    hasta_erisimini_dogrula(row.patient_id, db, mevcut_personel)

    row.is_reviewed_by_doctor = True
    row.reviewed_by_user_id = mevcut_personel.id
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _serialize_triage_log(row)
