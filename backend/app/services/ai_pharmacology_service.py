"""
AI Dental Farmakoloji, İlaç-Alerji Çapraz Reaksiyon ve Kontrendikasyon Denetim Motoru (Phase 24).

Hastanın veritabanındaki canlı anamnez (PatientIntake: alerjiler, sistemik hastalıklar,
kullandığı ilaçlar, gebelik/özel durumlar) ve aktif reçete (Prescription) kayıtlarını okuyarak
hekimin yazmak üzere olduğu ilaçları 6 farmakolojik güvenlik kural kümesine göre denetler.
"""

from __future__ import annotations

from typing import List, Tuple

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.patient import Patient
from app.models.patient_intake import PatientIntake
from app.models.prescription import Prescription, PrescriptionStatus
from app.schemas.ai_clinical import (
    MedicationSafetyAlert,
    PrescriptionSafetyCheckRequest,
    PrescriptionSafetyCheckResponse,
)

BETA_LACTAM_KEYWORDS = (
    "amoksisilin",
    "amoxicillin",
    "augmentin",
    "klamoks",
    "largopen",
    "ampisilin",
    "penisilin",
    "penicillin",
    "sefuroksim",
    "sefalosporin",
    "cefuroxime",
    "cephalexin",
)

NSAID_KEYWORDS = (
    "ibuprofen",
    "brufen",
    "apranax",
    "naproksen",
    "naproxen",
    "majezik",
    "flurbiprofen",
    "diklofenak",
    "diclofenac",
    "voltaren",
    "cataflam",
    "arveles",
    "deksketoprofen",
    "dexketoprofen",
    "aspirin",
    "etodolak",
)

TETRACYCLINE_QUINOLONE_KEYWORDS = (
    "tetrasiklin",
    "doksisiklin",
    "doxycycline",
    "monodoks",
    "siprofloksasin",
    "ciprofloxacin",
    "cipro",
)

MACROLIDE_LINCOSAMIDE_KEYWORDS = (
    "klindamisin",
    "clindamycin",
    "cleocin",
    "klindan",
    "azitromisin",
    "azithromycin",
    "klaritromisin",
)


def _norm(text: str) -> str:
    return (
        (text or "")
        .replace("İ", "i")
        .replace("I", "i")
        .lower()
        .replace("\u0307", "")
        .replace("ı", "i")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def _contains_any(haystack: str, needles: Tuple[str, ...]) -> bool:
    h = _norm(haystack)
    return any(_norm(n) in h for n in needles)


def evaluate_prescription_safety(
    db: Session,
    patient: Patient,
    payload: PrescriptionSafetyCheckRequest,
) -> PrescriptionSafetyCheckResponse:
    latest_intake = (
        db.query(PatientIntake)
        .filter(
            PatientIntake.clinic_id == patient.clinic_id,
            PatientIntake.patient_id == patient.id,
        )
        .order_by(desc(PatientIntake.updated_at), desc(PatientIntake.id))
        .first()
    )

    active_prescriptions = (
        db.query(Prescription)
        .filter(
            Prescription.clinic_id == patient.clinic_id,
            Prescription.patient_id == patient.id,
            Prescription.status == PrescriptionStatus.ISSUED,
        )
        .order_by(desc(Prescription.created_at))
        .limit(5)
        .all()
    )

    active_med_names: List[str] = []
    for rx in active_prescriptions:
        for item in rx.items:
            if item.medication_name:
                active_med_names.append(item.medication_name.strip())

    allergies_raw = (latest_intake.allergies if latest_intake and latest_intake.allergies else "") or ""
    med_history_raw = (
        (latest_intake.medical_history if latest_intake and latest_intake.medical_history else "") or ""
    )
    intake_meds_raw = (
        (latest_intake.medications if latest_intake and latest_intake.medications else "") or ""
    )
    special_raw = (
        (latest_intake.special_conditions if latest_intake and latest_intake.special_conditions else "")
        or ""
    )

    combined_conditions = " | ".join(
        part for part in [med_history_raw, special_raw, intake_meds_raw] if part.strip()
    )

    has_penicillin_allergy = _contains_any(
        allergies_raw, ("penisilin", "penicillin", "amoksisilin", "beta-laktam", "augmentin")
    )
    has_nsaid_allergy = _contains_any(
        allergies_raw, ("nsaii", "nsaid", "aspirin", "ibuprofen", "agri kesici", "apranax", "majezik")
    )
    has_clinda_allergy = _contains_any(allergies_raw, ("klindamisin", "makrolid", "azitromisin"))

    has_ulcer_asthma_renal = _contains_any(
        combined_conditions,
        ("ulser", "gastrit", "mide kanama", "astim", "bobrek", "renal"),
    )
    has_anticoagulant = _contains_any(
        combined_conditions,
        (
            "kan sulandirici",
            "warfarin",
            "coumadin",
            "klopidogrel",
            "plavix",
            "rivaroksaban",
            "xarelto",
            "apiksaban",
            "eliquis",
            "aspirin",
        ),
    )
    is_pregnant_or_lactating = _contains_any(
        combined_conditions, ("gebe", "hamile", "emzir", "懷孕", "pregnancy", "trimester")
    )
    has_liver_disease = _contains_any(
        combined_conditions, ("karaciger", "hepatit", "siroz", "hepatic")
    )

    alerts: List[MedicationSafetyAlert] = []
    seen_classes: List[str] = []

    for raw_med in payload.medications:
        med = raw_med.strip()
        if not med:
            continue

        is_beta_lactam = _contains_any(med, BETA_LACTAM_KEYWORDS)
        is_nsaid = _contains_any(med, NSAID_KEYWORDS)
        is_tetra_quin = _contains_any(med, TETRACYCLINE_QUINOLONE_KEYWORDS)
        is_macro_clinda = _contains_any(med, MACROLIDE_LINCOSAMIDE_KEYWORDS)
        is_paracetamol = _contains_any(med, ("parasetamol", "paracetamol", "parol", "minoset"))
        is_metronidazole = _contains_any(med, ("metronidazol", "flagyl", "nidazol"))

        # 1. Penisilin / Beta-Laktam Çapraz Alerji Kalkanı
        if is_beta_lactam and has_penicillin_allergy:
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="CRITICAL",
                    interaction_type="ALLERGY_CONTRAINDICATION",
                    reason_tr=(
                        f"Hastanın anamnezinde kayıtlı '{allergies_raw}' nedeniyle Beta-Laktam / "
                        "Penisilin grubu antibiyotik kullanımı anafilaksi riski taşır (Kontrendike)."
                    ),
                    safe_alternative_tr="Klindamisin 300 mg (3x1) veya Azitromisin 500 mg (1x1)",
                )
            )

        # 2. NSAİİ Alerjisi veya Ülser/Astım/Böbrek Riski
        if is_nsaid and (has_nsaid_allergy or has_ulcer_asthma_renal):
            sev = "CRITICAL" if has_nsaid_allergy else "HIGH"
            why = (
                f"Kayıtlı alerji ('{allergies_raw}') nedeniyle NSAİİ grubu analjezik kontrendikedir."
                if has_nsaid_allergy
                else "Hastanın mide ülseri/gastrit, astım veya böbrek öyküsü nedeniyle NSAİİ bronkospazm ve GI kanama riskini artırır."
            )
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity=sev,
                    interaction_type="CONDITION_CONTRAINDICATION",
                    reason_tr=why,
                    safe_alternative_tr="Parasetamol 500 mg (3x1, maks 3g/gün)",
                )
            )

        # 3. Antikoagülan (Kan Sulandırıcı) İlaç Etkileşimi
        if has_anticoagulant and (is_nsaid or is_metronidazole):
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="HIGH",
                    interaction_type="DRUG_INTERACTION",
                    reason_tr=(
                        "Hasta antikoagülan / kan sulandırıcı kullanıyor: NSAİİ veya Metronidazol "
                        "trombosit agregasyonunu bozup INR ve cerrahi sonrası kanama riskini yükseltir."
                    ),
                    safe_alternative_tr="Parasetamol 500 mg (Analjezik olarak güvenli seçenek)",
                )
            )

        # 4. Gebelik & Emzirme Teratojenite Kalkanı
        if is_pregnant_or_lactating and (is_tetra_quin or is_nsaid):
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="CRITICAL" if is_tetra_quin else "HIGH",
                    interaction_type="PREGNANCY_SAFETY",
                    reason_tr=(
                        "Gebelik/emzirme kaydı mevcut: Tetrasiklin/Kinolon fetal diş-kemik gelişimini bozar; "
                        "NSAİİ özellikle 3. trimesterde duktus arteriozus erken kapanma riski taşır."
                    ),
                    safe_alternative_tr=(
                        "Parasetamol 500 mg"
                        if is_nsaid
                        else (
                            "Klindamisin 300 mg"
                            if has_penicillin_allergy
                            else "Amoksisilin 500 mg (FDA Kategori B)"
                        )
                    ),
                )
            )

        # 5. Klindamisin/Makrolid Alerjisi veya Karaciğer Hastalığı
        if is_macro_clinda and has_clinda_allergy:
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="CRITICAL",
                    interaction_type="ALLERGY_CONTRAINDICATION",
                    reason_tr=f"Kayıtlı '{allergies_raw}' nedeniyle linkozamid/makrolid kullanımı kontrendikedir.",
                    safe_alternative_tr="Amoksisilin+Klavulanat 1000 mg (Penisilin alerjisi yoksa)",
                )
            )
        if is_paracetamol and has_liver_disease:
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="MODERATE",
                    interaction_type="DOSAGE_ADJUSTMENT",
                    reason_tr="Karaciğer hastalığı öyküsü mevcut: Parasetamol günlük toplam dozu 2000 mg ile sınırlandırılmalıdır.",
                    safe_alternative_tr="Parasetamol 500 mg (2x1 düşük doz rejimi)",
                )
            )

        # 6. Çift NSAİİ / Çift Antibiyotik ve Aktif Reçete Mükerrerlik Kontrolü
        med_class = (
            "NSAID"
            if is_nsaid
            else ("ANTIBIOTIC" if (is_beta_lactam or is_macro_clinda or is_tetra_quin) else "")
        )
        if med_class and med_class in seen_classes:
            alerts.append(
                MedicationSafetyAlert(
                    medication_name=med,
                    severity="MODERATE",
                    interaction_type="DUPLICATE_THERAPY",
                    reason_tr=f"Aynı reçetede birden fazla {med_class} grubu etken madde bir arada yazıldı.",
                    safe_alternative_tr="Tekil analjezik / tekil uygun spektrumlu antibiyotik seçin",
                )
            )
        if med_class:
            seen_classes.append(med_class)

        for existing in active_med_names:
            if _norm(med.split()[0]) in _norm(existing):
                alerts.append(
                    MedicationSafetyAlert(
                        medication_name=med,
                        severity="MODERATE",
                        interaction_type="ACTIVE_PRESCRIPTION_OVERLAP",
                        reason_tr=f"Hastanın zaten aktif reçetesinde benzer ilaç ('{existing}') bulunuyor.",
                        safe_alternative_tr="Mevcut aktif reçete süresini kontrol edin",
                    )
                )
                break

    if any(a.severity == "CRITICAL" for a in alerts):
        overall = "CRITICAL_CONTRAINDICATION"
        summary = (
            f"🚨 DİKKAT: {len(alerts)} farmakolojik güvenlik uyarısı saptandı! "
            "Kritik alerji veya kontrendikasyon nedeniyle işaretli ilaçların alternatifleriyle değiştirilmesi önerilir."
        )
    elif any(a.severity in ("HIGH", "MODERATE") for a in alerts):
        overall = "CAUTION"
        summary = (
            f"⚠️ {len(alerts)} klinik etkileşim / doz uyarısı saptandı. "
            "Hastanın sistemik durumu ve mevcut ilaçlarıyla birlikte değerlendiriniz."
        )
    else:
        overall = "SAFE"
        summary = (
            "✓ Hastanın kayıtlı anamnez alerjileri, sistemik hastalıkları ve aktif reçeteleriyle "
            "bilinen kritik ilaç etkileşimi veya kontrendikasyon saptanmadı."
        )

    return PrescriptionSafetyCheckResponse(
        patient_id=patient.id,
        overall_safety_status=overall,  # type: ignore[arg-type]
        patient_allergies_summary=allergies_raw or "Kayıtlı ilaç alerjisi yok",
        patient_conditions_summary=combined_conditions or "Kayıtlı sistemik risk yok",
        active_prescriptions_checked=active_med_names,
        alerts=alerts,
        summary_tr=summary,
    )
