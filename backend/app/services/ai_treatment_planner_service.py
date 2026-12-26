"""
AI Çürük & Radyoloji Bulgularından Klinik Öncelik Sıralı Otomatik Tedavi Planı
ve Maliyet Sentezleme Servisi (Phase 21).

Algoritmik Yaklaşım (Klinik Faz & Aciliyet Ağırlıklı Sıralama):
- Faz I (Acil Endodonti / Cerrahi Enfeksiyon Kontrolü): D2-D3 derin pulpal lezyonlar ve çekim gerektiren dişler (Ağırlık: 100)
- Faz II (Kesin Restoratif Çürük Kontrolü): D1 orta dentin çürükleri ve kuron kırıkları (Ağırlık: 65)
- Faz III (Koruyucu & Minimal İnvaziv Tedavi): E1-E2 başlangıç mine demineralizasyonları (Ağırlık: 35)
- Aynı faz içinde güven skoru (confidence) ve çiğneme yükü yüksek posterior azı dişleri (6, 7 numaralı molarlar) önceliklendirilir.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.clinical import ToothFinding
from app.models.service import Service
from app.models.user import User
from app.schemas.ai_clinical import (
    ApplyDetectionToOdontogramRequest,
    GenerateAiTreatmentPlanRequest,
    GenerateAiTreatmentPlanResponse,
    ScheduledPlanStepSummary,
)
from app.schemas.clinical import (
    ToothFindingCreate,
    TreatmentPlanCreate,
    TreatmentPlanItemCreate,
)
from app.services import clinical_service


def _score_and_classify_detection(
    det: ApplyDetectionToOdontogramRequest,
) -> Tuple[float, str, str, float, List[str]]:
    """
    Her lezyon için (öncelik_skoru, klinik_faz_etiketi, önerilen_işlem_adı, referans_ücret_TL, servis_arama_anahtarları) döndürür.
    """
    sev = (det.severity_code or "").upper()
    sev_tr = (det.severity_label_tr or "").lower()
    ftype = (det.finding_type or "caries").lower()
    conf = float(det.confidence if det.confidence is not None else 0.85)

    # FDI diş numarasının son hanesi 6 veya 7 ise ana çiğneme molar dişidir (+4 öncelik bonusu)
    tooth_unit = det.tooth_number % 10
    molar_bonus = 4.0 if tooth_unit in (6, 7) else 1.5 if tooth_unit in (4, 5) else 0.0

    if ftype == "extraction_required":
        base_w = 105.0
        phase = "Faz I — Acil Cerrahi & Enfeksiyon Kontrolü"
        proc_name = "Cerrahi Diş Çekimi & Soket Küretajı"
        ref_cost = 2400.0
        keywords = ["çekim", "cerrahi", "extraction"]
    elif sev == "D2_D3_DEEP_PULPAL" or "pulpa" in sev_tr or "derin" in sev_tr or ftype == "root_canal":
        base_w = 95.0
        phase = "Faz I — Endodontik Pulpa & Ağrı Kontrolü"
        proc_name = "Kanal Tedavisi (Endodonti) + Kompozit Üst Restorasyon"
        ref_cost = 4200.0
        keywords = ["kanal", "endodonti", "root"]
    elif sev == "D1_SUPERFICIAL_DENTIN" or "dentin" in sev_tr or ftype == "fracture":
        base_w = 65.0
        phase = "Faz II — Restoratif Çürük Temizliği & Dolgu"
        proc_name = "Kompozit Dolgu (Posterior/Anterior Restorasyon)"
        ref_cost = 1850.0
        keywords = ["dolgu", "kompozit", "restoratif"]
    else:
        base_w = 35.0
        phase = "Faz III — Koruyucu Remineralizasyon & Fissür Örtücü"
        proc_name = "Topikal Florür Vernik & Koruyucu Fissür Örtücü"
        ref_cost = 950.0
        keywords = ["florür", "koruyucu", "fissür", "temizlik", "muayene"]

    priority_score = round(base_w + conf * 12.0 + molar_bonus, 2)
    return priority_score, phase, proc_name, ref_cost, keywords


def _match_clinic_service(
    services: List[Service], keywords: List[str]
) -> Optional[Service]:
    for kw in keywords:
        for srv in services:
            if kw in (srv.name or "").lower():
                return srv
    return None


def synthesize_ai_treatment_plan(
    db: Session,
    clinic_id: int,
    patient_id: int,
    payload: GenerateAiTreatmentPlanRequest,
    actor_user: User,
) -> GenerateAiTreatmentPlanResponse:
    """
    AI radyoloji tespitlerinden:
    1) Eksik Odontogram bulgularını mükerrer kayıt oluşturmadan senkronize eder,
    2) Klinik aciliyet puanına göre sıralanmış (Faz I -> Faz II -> Faz III) bir Tedavi Planı oluşturur.
    """
    # Yalnızca tedavi gerektiren lezyonları filtrele (mevcut sağlıklı dolguları atla)
    actionable = [
        d
        for d in payload.detections
        if d.finding_type != "filling" and (d.severity_code or "") != "RESTORATION_PRESENT"
    ]
    if not actionable:
        actionable = list(payload.detections)

    existing_findings = (
        db.query(ToothFinding)
        .filter(
            ToothFinding.clinic_id == clinic_id,
            ToothFinding.patient_id == patient_id,
            ToothFinding.status == "ACTIVE",
        )
        .all()
    )
    existing_pairs = {(f.tooth_number, f.finding_type) for f in existing_findings}

    clinic_services = (
        db.query(Service)
        .filter(Service.clinic_id == clinic_id, Service.is_active == True)
        .all()
    )

    created_findings_count = 0
    if payload.sync_odontogram_findings:
        for det in actionable:
            key = (det.tooth_number, det.finding_type)
            if key in existing_pairs:
                continue
            conf_str = f" (%{int(det.confidence * 100)} güven)" if det.confidence else ""
            note_txt = (
                det.notes
                or f"AI Tedavi Planlayıcı Bulgusu{conf_str}: {det.severity_label_tr or det.finding_type}"
            )
            clinical_service.create_tooth_finding(
                db=db,
                clinic_id=clinic_id,
                patient_id=patient_id,
                finding_in=ToothFindingCreate(
                    tooth_number=det.tooth_number,
                    finding_type=det.finding_type,
                    surface=det.surface or "occlusal",
                    notes=note_txt,
                ),
                actor_user=actor_user,
            )
            existing_pairs.add(key)
            created_findings_count += 1

    # Lezyonları klinik aciliyet puanına göre büyükten küçüğe sırala
    scored_rows = []
    for det in actionable:
        p_score, phase_tr, proc_name, ref_cost, keywords = _score_and_classify_detection(det)
        matched_srv = _match_clinic_service(clinic_services, keywords)
        scored_rows.append(
            {
                "det": det,
                "priority_score": p_score,
                "phase_tr": phase_tr,
                "procedure_name": matched_srv.name if matched_srv else proc_name,
                "estimated_cost": ref_cost,
                "service_id": matched_srv.id if matched_srv else None,
            }
        )

    scored_rows.sort(key=lambda r: r["priority_score"], reverse=True)

    today_str = datetime.now().strftime("%d.%m.%Y")
    plan_title = (
        payload.plan_title.strip()
        if payload.plan_title and payload.plan_title.strip()
        else f"AI Destekli Önceliklendirilmiş Tedavi Planı ({today_str})"
    )

    rationale = (
        "Tedavi adımları klinik aciliyet algoritmasıyla Faz I (pulpa/enfeksiyon riski), "
        "Faz II (dentin restorasyonu) ve Faz III (koruyucu mine tedavisi) sırasıyla dizilmiştir."
    )

    created_plan = clinical_service.create_treatment_plan(
        db=db,
        clinic_id=clinic_id,
        patient_id=patient_id,
        plan_in=TreatmentPlanCreate(
            title=plan_title,
            description=rationale,
        ),
        actor_user=actor_user,
    )

    step_summaries: List[ScheduledPlanStepSummary] = []
    total_cost = 0.0

    for seq_idx, row in enumerate(scored_rows, start=1):
        det = row["det"]
        cost = float(row["estimated_cost"])
        total_cost += cost
        desc = (
            f"{row['phase_tr']} • Diş #{det.tooth_number} ({(det.surface or 'occlusal').upper()}) "
            f"— Öncelik Skoru: {row['priority_score']}"
        )

        clinical_service.add_treatment_plan_item(
            db=db,
            clinic_id=clinic_id,
            patient_id=patient_id,
            plan_id=created_plan.id,
            item_in=TreatmentPlanItemCreate(
                tooth_number=det.tooth_number,
                service_id=row["service_id"],
                procedure_name=row["procedure_name"],
                description=desc,
                estimated_cost=cost,
                sequence_order=seq_idx,
            ),
            actor_user=actor_user,
        )

        step_summaries.append(
            ScheduledPlanStepSummary(
                sequence_order=seq_idx,
                tooth_number=det.tooth_number,
                clinical_phase_tr=row["phase_tr"],
                procedure_name=row["procedure_name"],
                priority_score=row["priority_score"],
                estimated_cost=cost,
                matched_service_id=row["service_id"],
            )
        )

    return GenerateAiTreatmentPlanResponse(
        treatment_plan_id=created_plan.id,
        plan_title=created_plan.title,
        status=created_plan.status,
        created_findings_count=created_findings_count,
        scheduled_items_count=len(step_summaries),
        total_estimated_cost=round(total_cost, 2),
        scheduling_rationale_tr=rationale,
        steps=step_summaries,
    )
