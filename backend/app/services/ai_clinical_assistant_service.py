"""
Hasta Profili, Odontogram, İşlem Geçmişi ve Anamnez (Intake) Duyarlı
Muayene Öncesi (PRE_VISIT) Triyaj & Muayene Sonrası (POST_VISIT) Klinik Bakım Asistanı.

Algoritmik Yaklaşım:
- Ağırlıklı Çok-Kriterli Klinik Semptom Skorlama (Weighted Clinical Decision & Triage Engine)
- Hasta Veritabanı Bağlam Füzyonu (Odontogram aktif çürükleri, son yapılan işlemler, reçete ilaçları, alerjiler)
- Kırmızı Bayrak (Red-Flag) Enfeksiyon / Kanama / Alveolit Erken Uyarı Kuralları
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus
from app.models.clinical import ClinicalProcedure, ToothFinding
from app.models.instruction import PatientInstruction
from app.models.patient import Patient
from app.models.patient_intake import PatientIntake
from app.models.prescription import Prescription, PrescriptionStatus
from app.schemas.ai_clinical import (
    ClinicalAssistantMessageRequest,
    ClinicalAssistantResponse,
    PatientClinicalContextSummary,
    ProbableConditionItem,
)

# Semptom anahtar kelimeleri ve klinik triyaj ağırlıkları
SYMPTOM_RULES: Dict[str, Tuple[int, str, str]] = {
    "facial_swelling_fever": (
        46,
        "Akut Odontojenik Enfeksiyon / Fasiyal Selülit Riski",
        "Ağız, Diş ve Çene Cerrahisi / Acil Klinik",
    ),
    "spontaneous_night_pain": (
        34,
        "Semptomatik İrreversible Pulpitis (Pulpa İltihabı)",
        "Endodonti (Kanal Tedavisi)",
    ),
    "hot_lingering_pain": (
        28,
        "İlerlemiş Pulpal Etkilenme / Periapikal Hassasiyet",
        "Endodonti (Kanal Tedavisi)",
    ),
    "broken_filling_tooth": (
        22,
        "Kuron Kırığı / Sekonder Çürük veya Düşmüş Restorasyon",
        "Restoratif Diş Tedavisi",
    ),
    "cold_sweet_sensitivity": (
        18,
        "Reversible Pulpitis / Dentin Çürüğü (D1-D2)",
        "Restoratif Diş Tedavisi",
    ),
    "chewing_pain": (
        24,
        "Akut Apikal Periodontitis / Çatlak Diş Sendromu",
        "Endodonti / Restoratif Diş Tedavisi",
    ),
    "bleeding_gums": (
        15,
        "Gingivitis / Kronik Periodontal Enflamasyon",
        "Periodontoloji (Diş Eti Hastalıkları)",
    ),
}


def build_patient_clinical_context(db: Session, patient: Patient) -> PatientClinicalContextSummary:
    """
    Hastanın veritabanındaki aktif Odontogram bulgularını, yapılan son işlemleri,
    aktif reçetelerini, anamnez (alerji/kronik hastalık) uyarılarını ve randevusunu derler.
    """
    now = datetime.now(timezone.utc)

    active_findings = (
        db.query(ToothFinding)
        .filter(
            ToothFinding.patient_id == patient.id,
            ToothFinding.clinic_id == patient.clinic_id,
            ToothFinding.status == "ACTIVE",
        )
        .all()
    )

    caries_teeth = sorted(
        list({f.tooth_number for f in active_findings if f.finding_type == "caries"})
    )

    procedures = (
        db.query(ClinicalProcedure)
        .filter(
            ClinicalProcedure.patient_id == patient.id,
            ClinicalProcedure.clinic_id == patient.clinic_id,
        )
        .order_by(desc(ClinicalProcedure.performed_at))
        .limit(5)
        .all()
    )

    recent_proc_labels: List[str] = []
    last_proc_date: Optional[str] = None
    for idx, proc in enumerate(procedures):
        tooth_prefix = f"Diş #{proc.tooth_number}: " if proc.tooth_number else ""
        recent_proc_labels.append(f"{tooth_prefix}{proc.procedure_name}")
        if idx == 0 and proc.performed_at:
            last_proc_date = proc.performed_at.strftime("%d.%m.%Y")

    prescriptions = (
        db.query(Prescription)
        .filter(
            Prescription.patient_id == patient.id,
            Prescription.clinic_id == patient.clinic_id,
            Prescription.status == PrescriptionStatus.ISSUED,
        )
        .order_by(desc(Prescription.created_at))
        .limit(2)
        .all()
    )

    active_meds: List[str] = []
    for rx in prescriptions:
        for item in rx.items:
            active_meds.append(f"{item.medication_name} ({item.dosage}, {item.frequency})")

    latest_intake = (
        db.query(PatientIntake)
        .filter(
            PatientIntake.patient_id == patient.id,
            PatientIntake.clinic_id == patient.clinic_id,
        )
        .order_by(desc(PatientIntake.created_at))
        .first()
    )

    known_allergies: Optional[str] = None
    medical_alerts: List[str] = []
    if latest_intake:
        if latest_intake.allergies and latest_intake.allergies.strip():
            known_allergies = latest_intake.allergies.strip()
            medical_alerts.append(f"Alerji Kaydı: {known_allergies}")
        if latest_intake.medical_history and latest_intake.medical_history.strip():
            medical_alerts.append(f"Sistemik Öykü: {latest_intake.medical_history.strip()}")
        if latest_intake.medications and latest_intake.medications.strip():
            medical_alerts.append(f"Düzenli İlaç: {latest_intake.medications.strip()}")
        if latest_intake.special_conditions and latest_intake.special_conditions.strip():
            medical_alerts.append(f"Özel Durum: {latest_intake.special_conditions.strip()}")

    next_app = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient.id,
            Appointment.clinic_id == patient.clinic_id,
            Appointment.start_datetime >= now,
            Appointment.status != AppointmentStatus.CANCELLED,
        )
        .order_by(asc(Appointment.start_datetime))
        .first()
    )

    upcoming_date = (
        next_app.start_datetime.strftime("%d.%m.%Y %H:%M") if next_app and next_app.start_datetime else None
    )

    return PatientClinicalContextSummary(
        patient_id=patient.id,
        full_name=f"{patient.first_name} {patient.last_name}".strip(),
        active_findings_count=len(active_findings),
        active_caries_teeth=caries_teeth,
        recent_procedures=recent_proc_labels,
        active_medications=active_meds,
        known_allergies=known_allergies,
        medical_alerts=medical_alerts,
        upcoming_appointment_date=upcoming_date,
        last_procedure_date=last_proc_date,
    )


def _detect_symptoms_from_turkish_text(text: str, explicit_symptoms: List[str]) -> List[str]:
    low = text.lower()
    detected = set(explicit_symptoms)

    if any(k in low for k in ["şişlik", "şişti", "ateş", "yutkun", "apse", "iltihap"]):
        detected.add("facial_swelling_fever")
    if any(k in low for k in ["gece", "uyandır", "zonkl", "durduk yere", "nabız"]):
        detected.add("spontaneous_night_pain")
    if any(k in low for k in ["sıcak", "çay", "çorba"]):
        detected.add("hot_lingering_pain")
    if any(k in low for k in ["kırıl", "kırık", "dolgum düştü", "düştü", "oyuk"]):
        detected.add("broken_filling_tooth")
    if any(k in low for k in ["soğuk", "tatlı", "sızlıyor", "sızlama", "hassasiyet"]):
        detected.add("cold_sweet_sensitivity")
    if any(k in low for k in ["çiğnerken", "basınca", "ısırınca", "üstüne bas"]):
        detected.add("chewing_pain")
    if any(k in low for k in ["kanama", "kanıyor", "diş eti", "fırçalarken"]):
        detected.add("bleeding_gums")

    return list(detected)


def _classify_triage_level(score: int) -> Tuple[str, str]:
    if score >= 75:
        return "EMERGENCY_IMMEDIATE", "🔴 ACİL KLİNİK MÜDAHALE (Aynı Gün)"
    if score >= 50:
        return "URGENT_SAME_DAY", "🟠 ÖNCELİKLİ MUAYENE (24 Saat İçinde)"
    if score >= 28:
        return "PRIORITY_48H", "🟡 YAKIN TAKİP RANDEVUSU (48-72 Saat)"
    return "ROUTINE", "🟢 RUTİN KONTROL & KORUYUCU MUAYENE"


def evaluate_clinical_assistant_turn(
    db: Session,
    patient: Patient,
    req: ClinicalAssistantMessageRequest,
) -> ClinicalAssistantResponse:
    """
    Hasta profili ile kullanıcı mesajını birleştirerek:
    - PRE_VISIT modunda: Semptom + AI Röntgen bulgularından triyaj aciliyet skoru ve ön tanı üretir.
    - POST_VISIT modunda: Yapılan son işlemler, reçeteler ve bakım talimatlarına göre komplikasyon taraması yapar.
    """
    ctx = build_patient_clinical_context(db, patient)
    low_msg = req.message.lower()
    matched_symptoms = _detect_symptoms_from_turkish_text(req.message, req.selected_symptoms)

    red_flags: List[str] = []
    checklist: List[str] = []
    conditions: List[ProbableConditionItem] = []

    if req.mode == "PRE_VISIT":
        score = 12
        recommended_dept = "Genel Diş Hekimliği & Oral Diagnoz"

        # 1. Semptom katkıları
        highest_weight = 0
        for sym in matched_symptoms:
            if sym in SYMPTOM_RULES:
                w_val, cond_name, dept = SYMPTOM_RULES[sym]
                score += w_val
                prob = min(92, 42 + w_val)
                conditions.append(
                    ProbableConditionItem(
                        condition_name=cond_name,
                        probability_percent=prob,
                        rationale=f"Bildirilen semptom profili ('{sym}') ile klinik korelasyon.",
                    )
                )
                if w_val > highest_weight:
                    highest_weight = w_val
                    recommended_dept = dept

        # 2. Ağrı ölçeği (VAS 0-10) ve süre katkısı
        if req.pain_scale is not None:
            score += int(req.pain_scale * 2.5)
        if req.symptom_duration_days is not None and req.symptom_duration_days >= 4:
            score += 8

        # 3. Hastanın mevcut Odontogram çürük geçmişi katkısı
        if ctx.active_caries_teeth:
            score += min(16, len(ctx.active_caries_teeth) * 6)
            teeth_txt = ", ".join(f"#{t}" for t in ctx.active_caries_teeth)
            conditions.append(
                ProbableConditionItem(
                    condition_name=f"Kayıtlı Aktif Çürük İlerlemesi ({teeth_txt})",
                    probability_percent=74,
                    rationale=f"Klinik Odontogram şemanızda {teeth_txt} numaralı dişlerde aktif çürük kaydı mevcut.",
                )
            )

        # 4. AI Röntgen Ön-Tarama füzyonu
        if req.attached_caries_count and req.attached_caries_count > 0:
            if req.attached_highest_severity == "D2_D3_DEEP_PULPAL":
                score += 26
                recommended_dept = "Endodonti / Restoratif Diş Tedavisi"
                conditions.append(
                    ProbableConditionItem(
                        condition_name="AI Radyoloji: Derin Dentin / Pulpa Komşuluğunda Çürük (D2-D3)",
                        probability_percent=86,
                        rationale="Yüklenen röntgende CLAHE + Black-Hat analizinde yüksek radyolüsensi kaybı saptandı.",
                    )
                )
            else:
                score += 14
                conditions.append(
                    ProbableConditionItem(
                        condition_name="AI Radyoloji: Mine/Dentin Demineralizasyon Odağı",
                        probability_percent=78,
                        rationale=f"Ön-tarama görüntüsünde {req.attached_caries_count} adet çürük şüphesi tespit edildi.",
                    )
                )

        if "facial_swelling_fever" in matched_symptoms:
            red_flags.append(
                "Yüzde şişlik, ateş veya yutkunma güçlüğü akut enfeksiyon yayılımı belirtisi olabilir; sıcak kompres uygulamayın ve aynı gün kliniğe başvurun."
            )
        if ctx.known_allergies:
            red_flags.append(
                f"Profilinizde '{ctx.known_allergies}' alerji kaydı bulunuyor; hekim muayenesi olmadan antibiyotik veya ağrı kesici kullanmayın."
            )

        score = min(99, max(10, score))
        triage_level, triage_badge = _classify_triage_level(score)

        if not conditions:
            conditions.append(
                ProbableConditionItem(
                    condition_name="Genel Oral Diagnoz & Radyografik Kontrol Gereksinimi",
                    probability_percent=60,
                    rationale="Spesifik akut pulpal bulgu saptanmadı; klinik muayene ile netleştirilmelidir.",
                )
            )

        conditions.sort(key=lambda c: c.probability_percent, reverse=True)

        checklist = [
            f"Önerilen Klinik Branş: {recommended_dept}",
            "Muayene öncesi ağrıyan bölgeye kolonya, alkol veya doğrudan aspirin temas ettirmeyin (mukoza yanığı yapar).",
            "Şikayet bölgesini yumuşak fırça ve ılık suyla temiz tutun; aşırı sıcak/soğuk gıdalardan kaçının.",
        ]
        if ctx.upcoming_appointment_date:
            checklist.append(f"Mevcut Planlı Randevunuz: {ctx.upcoming_appointment_date}")
        else:
            checklist.append("Hasta Portalı > 'Randevu Al' adımı üzerinden uygun hekim saatini seçebilirsiniz.")

        caries_note = (
            f" Odontogram kaydınızda aktif izlenen dişleriniz ({', '.join('#' + str(t) for t in ctx.active_caries_teeth)}) "
            "şikayetinizle doğrudan ilişkili olabilir."
            if ctx.active_caries_teeth
            else ""
        )

        reply = (
            f"Merhaba {ctx.full_name}, muayene öncesi klinik profilinizi ve belirttiğiniz şikayetleri inceledim.{caries_note} "
            f"Triyaj değerlendirmeniz **{triage_badge}** (Aciliyet Skoru: {score}/100) seviyesindedir. "
            f"Öncelikli olarak **{recommended_dept}** değerlendirmesi önerilmektedir."
        )

        return ClinicalAssistantResponse(
            mode="PRE_VISIT",
            urgency_score=score,
            triage_level=triage_level,  # type: ignore[arg-type]
            triage_badge_tr=triage_badge,
            recommended_department=recommended_dept,
            assistant_reply_tr=reply,
            action_checklist=checklist,
            red_flag_alerts=red_flags,
            probable_conditions=conditions[:3],
            patient_context=ctx,
        )

    # --- POST_VISIT (MUAYENE SONRASI İŞLEM & REÇETE DUYARLI BAKIM ASİSTANI) ---
    latest_instructions = (
        db.query(PatientInstruction)
        .filter(
            PatientInstruction.patient_id == patient.id,
            PatientInstruction.clinic_id == patient.clinic_id,
        )
        .order_by(desc(PatientInstruction.issued_at))
        .limit(2)
        .all()
    )

    procs_joined = " ".join(ctx.recent_procedures).lower()
    had_extraction = any(k in procs_joined for k in ["çekim", "cerrahi", "extraction", "gömülü"])
    had_endo = any(k in procs_joined for k in ["kanal", "endodonti", "kuafaj", "root"])
    had_filling = any(k in procs_joined for k in ["dolgu", "kompozit", "restorasyon", "kuron"])

    score = 15
    recommended_dept = "Tedaviyi Yapan Hekim Kontrolü"

    # Muayene sonrası komplikasyon taraması
    has_heavy_bleeding = any(k in low_msg for k in ["kanama durmuyor", "çok kanıyor", "pıhtı", "ağız dolusu kan"])
    has_fever_swelling = any(k in low_msg for k in ["ateş", "şişlik arttı", "yutkunamıyorum", "iltihap", "irin"])
    has_high_bite = any(k in low_msg for k in ["yüksek", "basamıyorum", "kapanmıyor", "vuruyor"])
    has_throbbing_postop = any(k in low_msg for k in ["zonkluyor", "şiddetli ağrı", "dayanılmaz", "kötü koku"])

    if has_heavy_bleeding:
        score += 55
        red_flags.append(
            "Aktif durmayan kanama uyarısı: Temiz steril gazlı bezi çekim bölgesine koyup 30 dakika kesintisiz ısırın; tükürmeyin ve çalkalamayın."
        )
        conditions.append(
            ProbableConditionItem(
                condition_name="Post-Operatif Hemoraji (Pıhtı Bozulması)",
                probability_percent=84,
                rationale="İşlem sonrası devam eden aktif kanama bildirimi.",
            )
        )
    if has_fever_swelling:
        score += 50
        red_flags.append(
            "İşlem sonrası ateş veya artan şişlik sekonder enfeksiyon bulgusu olabilir; bugün kliniğimizle iletişime geçin."
        )
        conditions.append(
            ProbableConditionItem(
                condition_name="Post-Operatif Sekonder Enfeksiyon / Ödem",
                probability_percent=80,
                rationale="Tedavi sonrası ateş veya ilerleyen şişlik bildirimi.",
            )
        )
    if has_throbbing_postop and had_extraction:
        score += 42
        conditions.append(
            ProbableConditionItem(
                condition_name="Alveolit (Dry Socket / Kuru Soket) Şüphesi",
                probability_percent=79,
                rationale="Diş çekimi sonrası şiddetli ağrı/koku semptomu.",
            )
        )
    elif has_high_bite and (had_filling or had_endo):
        score += 24
        conditions.append(
            ProbableConditionItem(
                condition_name="Oklüzal Yükseklik (Erken Temas Hassasiyeti)",
                probability_percent=85,
                rationale="Dolgu/restorasyon sonrası kapanışta yükseklik hissi çiğneme ağrısı yapar; kısa bir polisaj ile düzeltilir.",
            )
        )

    if req.pain_scale is not None:
        score += int(req.pain_scale * 2)

    score = min(98, max(10, score))
    triage_level, triage_badge = _classify_triage_level(score)

    if had_extraction:
        checklist.extend(
            [
                "İlk 24 saat sigara, pipet kullanımı, sıcak yiyecekler ve kuvvetli çalkalamadan kesinlikle kaçının (pıhtıyı korur).",
                "İlk gün dışarıdan 10 dk buz uygulaması (10 dk ara ile) ödemi azaltır.",
            ]
        )
    elif had_endo:
        checklist.extend(
            [
                "Kanal tedavisi sonrası ilk 3-5 gün çiğneme sırasında hafif perküsyon (dokunma) hassasiyeti normaldir.",
                "Kalıcı üst restorasyon tamamlanana kadar o dişle sert kabuklu gıdalar kırmayın.",
            ]
        )
    elif had_filling:
        checklist.extend(
            [
                "Lokal anestezi (uyuşukluk) tamamen geçmeden dudak/dil ısırma riskine karşı yemek yemeyin.",
                "Derin dolgularda ilk 1-2 hafta soğuk hassasiyeti azalarak kaybolur; kapanışta yükseklik hissediyorsanız 5 dk'lık aşındırma için uğrayın.",
            ]
        )
    else:
        checklist.append(
            "Hekiminizin önerdiği ağız hijyeni ve kontrol takvimine düzenli devam edin."
        )

    if ctx.active_medications:
        checklist.append(f"Aktif Reçeteli İlaçlarınız: {'; '.join(ctx.active_medications)}")
    if latest_instructions:
        checklist.append(f"Hekim Bakım Notu ({latest_instructions[0].title}): {latest_instructions[0].content_snapshot[:140]}")
    if ctx.known_allergies:
        red_flags.append(f"İlaç Güvenliği Notu: '{ctx.known_allergies}' alerji kaydınız nedeniyle reçete dışı ilaç almayın.")

    if not conditions:
        conditions.append(
            ProbableConditionItem(
                condition_name="Normal Post-Operatif İyileşme Süreci",
                probability_percent=82,
                rationale="Kırmızı bayrak komplikasyon bulgusu saptanmadı.",
            )
        )

    proc_summary = (
        f"Son kayıtlı işleminiz ({ctx.recent_procedures[0]})"
        if ctx.recent_procedures
        else "Klinik dosya kaydınız"
    )

    reply = (
        f"Geçmiş olsun {ctx.full_name}. {proc_summary} ve profil bilgileriniz doğrultusunda durumunuzu değerlendirdim. "
        f"İyileşme takip durumunuz: **{triage_badge}** (Risk Skoru: {score}/100). "
        "Size özel bakım adımlarını ve dikkat etmeniz gereken uyarıları aşağıda listeledim."
    )

    return ClinicalAssistantResponse(
        mode="POST_VISIT",
        urgency_score=score,
        triage_level=triage_level,  # type: ignore[arg-type]
        triage_badge_tr=triage_badge,
        recommended_department=recommended_dept,
        assistant_reply_tr=reply,
        action_checklist=checklist,
        red_flag_alerts=red_flags,
        probable_conditions=conditions[:3],
        patient_context=ctx,
    )
