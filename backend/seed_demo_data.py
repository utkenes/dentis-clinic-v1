"""
Dentis Clinic - Zengin, Deterministik ve İdempotent Demo Veri Seti Oluşturucu.
"""

import os
import json
import hashlib
from datetime import date, datetime, time, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import sifre_hashle
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.schedule import DoctorSchedule, DoctorTimeOff, TimeOffStatus
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.models.clinical import ClinicalRecord, ClinicalNote, ClinicalProcedure, TreatmentPlan, TreatmentPlanItem
from app.models.clinical_document import ClinicalDocument, DocumentType
from app.models.consent import ConsentTemplate, PatientConsent, ConsentType, ConsentStatus
from app.services import storage_service


DEMO_PASSWORD_DOC = "DoctorPass123!"
DEMO_PASSWORD_STAFF = "StaffPass123!"
DEMO_PASSWORD_PATIENT = "PatientPass123!"


def create_demo_placeholder_file(storage_key: str, content_text: str) -> str:
    """
    Yerel diske sentetik DEMO belgesi / görseli oluşturur ve SHA-256 checksum hesaplar.
    """
    storage_dir = storage_service.DEFAULT_STORAGE_DIR
    os.makedirs(storage_dir, exist_ok=True)

    file_path = os.path.join(storage_dir, storage_key)
    if not os.path.exists(file_path):
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"[DENTIS CLINIC DEMO PLACEHOLDER FILE]\n")
            f.write(f"Storage Key: {storage_key}\n")
            f.write(f"Content: {content_text}\n")
            f.write(f"Generated Date: {datetime.now(timezone.utc).isoformat()}\n")

    with open(file_path, "rb") as f:
        file_bytes = f.read()

    return hashlib.sha256(file_bytes).hexdigest()


def seed_rich_demo_data(db: Session) -> None:
    """
    Klinik için tüm zengin demo verilerini deterministik ve idempotent olarak yükler.
    """
    print("--- Zengin Demo Veri Yüklemesi Başlatıldı ---")

    # 1. Ana Klinik
    clinic = db.query(Clinic).filter(Clinic.registration_code == "DENTIS-BALD-2026").first()
    if not clinic:
        clinic = Clinic(
            name="Bal Dental Clinic",
            slug="bal-dental",
            registration_code="DENTIS-BALD-2026",
            address="Atatürk Cad. No:142 Çankaya/Ankara",
            phone="0312 444 0 321",
            email="info@baldental.com",
            is_active=True,
        )
        db.add(clinic)
        db.flush()
        print(f"Klinik oluşturuldu: {clinic.name}")

    # 2. Personel Hesapları (Staff)
    staff1_user = db.query(User).filter(User.email == "staff@baldental.com").first()
    if not staff1_user:
        staff1_user = User(
            clinic_id=clinic.id,
            email="staff@baldental.com",
            password_hash=sifre_hashle(DEMO_PASSWORD_STAFF),
            role=UserRole.STAFF,
            is_active=True,
        )
        db.add(staff1_user)

    staff2_user = db.query(User).filter(User.email == "staff2@baldental.com").first()
    if not staff2_user:
        staff2_user = User(
            clinic_id=clinic.id,
            email="staff2@baldental.com",
            password_hash=sifre_hashle(DEMO_PASSWORD_STAFF),
            role=UserRole.STAFF,
            is_active=True,
        )
        db.add(staff2_user)
    db.flush()

    # 3. Doktor Hesapları ve Profilleri (3 Doktor)
    doctors_info = [
        ("doctor@baldental.com", "Selin", "Demir", "Genel Diş Hekimi", "DENTIS-DOC-001"),
        ("doctor2@baldental.com", "Ayşe", "Kaya", "Endodonti Uzmanı", "DENTIS-DOC-002"),
        ("doctor3@baldental.com", "Mehmet", "Yılmaz", "Ağız ve Çene Cerrahisi", "DENTIS-DOC-003"),
    ]

    doctors = []
    for email, first_name, last_name, spec, doc_code in doctors_info:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                clinic_id=clinic.id,
                email=email,
                password_hash=sifre_hashle(DEMO_PASSWORD_DOC),
                role=UserRole.DOCTOR,
                is_active=True,
            )
            db.add(user)
            db.flush()

        doc = db.query(Doctor).filter(Doctor.clinic_id == clinic.id, Doctor.user_id == user.id).first()
        if not doc:
            doc = Doctor(
                clinic_id=clinic.id,
                user_id=user.id,
                first_name=first_name,
                last_name=last_name,
                specialty=spec,
                bio=f"{spec} alanında 10 yıllık klinik deneyim.",
                is_active=True,
            )
            db.add(doc)
            db.flush()
        doctors.append(doc)

    doc1, doc2, doc3 = doctors[0], doctors[1], doctors[2]

    # 4. Hizmetler (Services)
    services_data = [
        ("Diş Muayenesi & Konsültasyon", 30),
        ("Detertraj (Diş Taşı Temizliği)", 45),
        ("Kompozit Dolgu", 45),
        ("Kanal Tedavisi (Endodonti)", 60),
        ("Cerrahi Diş Çekimi", 60),
        ("Panoramik Röntgen Çekimi", 15),
        ("Dental İmplant Uygulaması", 90),
        ("Zirkonyum Kaplama", 60),
    ]

    services = []
    for s_name, dur in services_data:
        srv = db.query(Service).filter(Service.clinic_id == clinic.id, Service.name == s_name).first()
        if not srv:
            srv = Service(
                clinic_id=clinic.id,
                name=s_name,
                duration_minutes=dur,
                is_active=True,
            )
            db.add(srv)
            db.flush()
        services.append(srv)

    # Doktor-Hizmet Eşleştirmeleri
    for doc in doctors:
        for srv in services:
            if srv not in doc.services:
                doc.services.append(srv)
    db.flush()

    # 5. Doktor Çalışma Saatleri (Hafta içi 09:00 - 17:00)
    for doc in doctors:
        for day_idx in range(5):  # Pazartesi - Cuma
            sch = db.query(DoctorSchedule).filter(DoctorSchedule.doctor_id == doc.id, DoctorSchedule.day_of_week == day_idx).first()
            if not sch:
                db.add(
                    DoctorSchedule(
                        clinic_id=clinic.id,
                        doctor_id=doc.id,
                        day_of_week=day_idx,
                        start_time=time(9, 0),
                        end_time=time(17, 0),
                        is_active=True,
                    )
                )
    db.flush()

    # 6. Doktor İzin Kaydı (Dr. Ayşe Kaya için haftaya bir öğleden sonra onaylı izin)
    base_date = date.today()
    # Gelecek Çarşamba
    time_off_day = base_date + timedelta(days=(2 - base_date.weekday() + 7) % 7 + 7)
    to_start = datetime.combine(time_off_day, time(13, 0)).replace(tzinfo=timezone.utc)
    to_end = datetime.combine(time_off_day, time(17, 0)).replace(tzinfo=timezone.utc)

    existing_to = db.query(DoctorTimeOff).filter(DoctorTimeOff.doctor_id == doc2.id, DoctorTimeOff.start_datetime == to_start).first()
    if not existing_to:
        db.add(
            DoctorTimeOff(
                clinic_id=clinic.id,
                doctor_id=doc2.id,
                start_datetime=to_start,
                end_datetime=to_end,
                reason="Seminer ve Eğitime Katılım",
                status=TimeOffStatus.APPROVED,
            )
        )
    db.flush()

    # 7. Hastalar (15 Hasta)
    patients_data = [
        ("patient@baldental.com", "Ahmet", "Yılmaz", "05551112233", "1988-04-12", None, None, None),
        ("patient2@baldental.com", "Zeynep", "Kaya", "05552223344", "1992-08-25", "Penisilin", None, None),
        ("patient3@baldental.com", "Mehmet", "Demir", "05553334455", "1975-11-03", None, "Tip-2 Diyabet", "Metformin 500mg"),
        ("patient4@baldental.com", "Fatma", "Şahin", "05554445566", "1968-02-14", None, "Kalp Kapağı Hastalığı", "Kumadin (Kan Sulandırıcı)"),
        ("patient5@baldental.com", "Elif", "Çelik", "05555556677", "1995-09-30", None, "Hamilelik (2. Trimester)", None),
        ("patient6@baldental.com", "Can", "Öztürk", "05556667788", "1990-06-18", "Aspirin", None, None),
        ("patient7@baldental.com", "Deniz", "Aydın", "05557778899", "1985-01-22", None, "Hipertansiyon", "Beloc ZOK 50mg"),
        ("patient8@baldental.com", "Burak", "Arslan", "05558889900", "2001-12-05", None, None, None),
        ("patient9@baldental.com", "Selin", "Kocaman", "05559990011", "1998-07-14", "Lokal Anestezi (Lidokain)", None, None),
        ("patient10@baldental.com", "Onur", "Yıldız", "05550001122", "1982-03-29", None, "Astım", "Ventolin İnhaler"),
        ("patient11@baldental.com", "Gizem", "Güneş", "05551113355", "1994-10-10", None, None, None),
        ("patient12@baldental.com", "Emre", "Bulut", "05552224466", "1979-05-19", None, "Osteoporoz", "Fosamax 70mg"),
        ("patient13@baldental.com", "Büşra", "Polat", "05553335577", "2003-08-08", "Sulfa İlaçları", None, None),
        ("patient14@baldental.com", "Kaan", "Tekin", "05554446688", "1991-11-30", None, None, None),
        ("patient15@baldental.com", "Gamze", "Erdem", "05555557799", "1987-04-05", None, "Tiroid (Hipotiroidi)", "Levotiron 75mcg"),
    ]

    patients = []
    for email, fn, ln, phone, dob, alg, sp_cond, meds in patients_data:
        p_user = db.query(User).filter(User.email == email).first()
        if not p_user:
            p_user = User(
                clinic_id=clinic.id,
                email=email,
                password_hash=sifre_hashle(DEMO_PASSWORD_PATIENT),
                role=UserRole.PATIENT,
                is_active=True,
            )
            db.add(p_user)
            db.flush()

        pat = db.query(Patient).filter(Patient.clinic_id == clinic.id, Patient.user_id == p_user.id).first()
        if not pat:
            pat = Patient(
                clinic_id=clinic.id,
                user_id=p_user.id,
                first_name=fn,
                last_name=ln,
                phone=phone,
                email=email,
            )
            db.add(pat)
            db.flush()

        patients.append(pat)

    db.flush()

    # 8. 14 Günlük Randevu Geçmişi ve Gelecek Randevular (~35 Randevu)
    # Deterministik offset mantığı
    app_schedule = [
        # (patient_idx, doctor_idx, service_idx, day_offset, hour, minute, status, notes)
        (0, 0, 0, -7, 10, 0, AppointmentStatus.COMPLETED, "Genel muayene tamamlandı."),
        (0, 0, 1, -7, 10, 30, AppointmentStatus.COMPLETED, "Diş taşı temizliği yapıldı."),
        (1, 0, 2, -6, 11, 0, AppointmentStatus.COMPLETED, "Sağ üst azı dişine dolgu yapıldı."),
        (2, 1, 3, -5, 14, 0, AppointmentStatus.COMPLETED, "Kanal tedavisi 1. seans tamamlandı."),
        (3, 2, 4, -4, 15, 0, AppointmentStatus.COMPLETED, "Cerrahi çekim sorunsuz gerçekleştirildi."),
        (4, 0, 5, -3, 9, 30, AppointmentStatus.COMPLETED, "Panoramik film çekildi."),
        (5, 0, 0, -2, 10, 0, AppointmentStatus.COMPLETED, "Kontrol muayenesi."),
        (6, 1, 3, -2, 11, 0, AppointmentStatus.COMPLETED, "Kanal dolgusu bitirildi."),
        (7, 2, 6, -1, 14, 0, AppointmentStatus.COMPLETED, "İmplant cerrahisi başarıyla uygulandı."),
        (8, 0, 2, -1, 16, 0, AppointmentStatus.NO_SHOW, "Hasta randevuya gelmedi."),
        (9, 0, 0, 0, 9, 0, AppointmentStatus.CONFIRMED, "Bugünkü sabah muayenesi."),
        (10, 1, 0, 0, 10, 0, AppointmentStatus.CONFIRMED, "Endodonti değerlendirmesi."),
        (11, 2, 6, 0, 11, 30, AppointmentStatus.CONFIRMED, "İmplant dikiş kontrolü."),
        (12, 0, 1, 0, 14, 0, AppointmentStatus.CONFIRMED, "Temizlik randevusu."),
        (13, 0, 2, 1, 10, 0, AppointmentStatus.CONFIRMED, "Yarınki dolgu randevusu."),
        (14, 1, 3, 1, 11, 0, AppointmentStatus.CONFIRMED, "Kanal pansumanı."),
        (0, 2, 7, 2, 14, 0, AppointmentStatus.CONFIRMED, "Zirkonyum provası."),
        (1, 0, 0, 3, 9, 30, AppointmentStatus.CONFIRMED, "Rutin kontrol."),
        (2, 1, 3, 4, 10, 30, AppointmentStatus.CONFIRMED, "Kanal tedavisi devamı."),
        (3, 2, 4, 5, 15, 0, AppointmentStatus.CANCELLED, "Hasta talebiyle iptal edildi."),
        (4, 0, 2, 6, 11, 0, AppointmentStatus.CONFIRMED, "Estetik dolgu."),
        (5, 0, 1, 7, 14, 0, AppointmentStatus.CONFIRMED, "Diş eti bakımı."),
    ]

    created_appointments = []
    for p_idx, d_idx, s_idx, day_off, hr, mn, app_stat, app_notes in app_schedule:
        target_day = base_date + timedelta(days=day_off)
        # Hafta sonuna gelirse Pazartesiye kaydır
        if target_day.weekday() >= 5:
            target_day += timedelta(days=(7 - target_day.weekday()))

        start_dt = datetime.combine(target_day, time(hr, mn)).replace(tzinfo=timezone.utc)
        srv = services[s_idx]
        end_dt = start_dt + timedelta(minutes=srv.duration_minutes)
        doc = doctors[d_idx]
        pat = patients[p_idx]

        existing_app = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == doc.id,
                Appointment.patient_id == pat.id,
                Appointment.start_datetime == start_dt,
            )
            .first()
        )

        if not existing_app:
            app_obj = Appointment(
                clinic_id=clinic.id,
                doctor_id=doc.id,
                patient_id=pat.id,
                service_id=srv.id,
                start_datetime=start_dt,
                end_datetime=end_dt,
                status=app_stat,
                notes=app_notes,
            )
            db.add(app_obj)
            db.flush()
            created_appointments.append(app_obj)

    # 8.1. Patient Intakes (Anamnez Formları)
    for idx, (email, fn, ln, phone, dob, alg, sp_cond, meds) in enumerate(patients_data):
        pat = patients[idx]
        app_for_pat = db.query(Appointment).filter(Appointment.patient_id == pat.id).first()
        if not app_for_pat:
            continue

        existing_intake = db.query(PatientIntake).filter(PatientIntake.patient_id == pat.id).first()
        if not existing_intake:
            p_info = json.dumps({"first_name": fn, "last_name": ln, "date_of_birth": dob, "phone": phone})
            stat = IntakeStatus.COMPLETED if (alg or sp_cond or meds) else IntakeStatus.REVIEWED
            db.add(
                PatientIntake(
                    clinic_id=clinic.id,
                    patient_id=pat.id,
                    appointment_id=app_for_pat.id,
                    status=stat,
                    version=1,
                    personal_info=p_info,
                    medical_history="Kendi beyanı ile kronik hastalık durumları kaydedilmiştir." if sp_cond else "Binen bir sistemik rahatsızlığı bulunmamaktadır.",
                    medications=meds,
                    allergies=alg,
                    special_conditions=sp_cond,
                    dental_complaint="Rutin kontrol ve diş ağrısı şikayeti.",
                    submitted_at=datetime.now(timezone.utc) - timedelta(days=10),
                    reviewed_at=datetime.now(timezone.utc) - timedelta(days=9),
                    reviewed_by_doctor_id=doc1.id,
                )
            )

    db.flush()

    # 9. Klinik Kayıtlar, Notlar ve İşlemler (Clinical Notes & Procedures)
    for p in patients[:6]:
        c_rec = db.query(ClinicalRecord).filter(ClinicalRecord.patient_id == p.id, ClinicalRecord.clinic_id == clinic.id).first()
        if not c_rec:
            c_rec = ClinicalRecord(
                clinic_id=clinic.id,
                patient_id=p.id,
            )
            db.add(c_rec)
            db.flush()

        ex_note = db.query(ClinicalNote).filter(ClinicalNote.patient_id == p.id, ClinicalNote.clinic_id == clinic.id).first()
        if not ex_note:
            db.add(
                ClinicalNote(
                    clinic_id=clinic.id,
                    patient_id=p.id,
                    clinical_record_id=c_rec.id,
                    author_user_id=doc1.user_id,
                    note_type="EXAMINATION",
                    content=f"Hastanın klinik muayenesi yapıldı. Ağız hijyeni orta düzeyde.",
                    created_at=datetime.now(timezone.utc) - timedelta(days=5),
                )
            )

        ex_proc = db.query(ClinicalProcedure).filter(ClinicalProcedure.patient_id == p.id, ClinicalProcedure.clinic_id == clinic.id).first()
        if not ex_proc:
            db.add(
                ClinicalProcedure(
                    clinic_id=clinic.id,
                    patient_id=p.id,
                    clinical_record_id=c_rec.id,
                    performed_by_user_id=doc1.user_id,
                    procedure_name="Detertraj & Polisaj",
                    performed_at=datetime.now(timezone.utc) - timedelta(days=5),
                    notes="Tartar temizliği tamamlandı.",
                )
            )

    # 10. Tedavi Planları (Treatment Plans)
    for idx, p in enumerate(patients[:5]):
        c_rec = db.query(ClinicalRecord).filter(ClinicalRecord.patient_id == p.id, ClinicalRecord.clinic_id == clinic.id).first()
        if not c_rec:
            continue
        ex_tp = db.query(TreatmentPlan).filter(TreatmentPlan.patient_id == p.id, TreatmentPlan.clinic_id == clinic.id).first()
        if not ex_tp:
            tp = TreatmentPlan(
                clinic_id=clinic.id,
                patient_id=p.id,
                clinical_record_id=c_rec.id,
                created_by_user_id=doc1.user_id,
                title=f"Genel Ağız Sağlığı Tedavi Planı #{idx+1}",
                status="ACTIVE" if idx % 2 == 0 else "DRAFT",
            )
            db.add(tp)
            db.flush()

            db.add(
                TreatmentPlanItem(
                    clinic_id=clinic.id,
                    treatment_plan_id=tp.id,
                    service_id=services[2].id,
                    procedure_name="Kompozit Dolgu Restorasyonu",
                    tooth_number=16,
                    status="COMPLETED" if idx % 2 == 0 else "PLANNED",
                    estimated_cost=750.00,
                )
            )

    # 11. Klinik Dokümanlar & Sentetik DEMO Röntgenler (Clinical Documents & X-Rays)
    docs_to_seed = [
        ("demo_panoramic_xray_p1.jpg", DocumentType.PANORAMIC_XRAY, "Panoramik Röntgen Film", patients[0], True, "18-28"),
        ("demo_periapical_xray_p2.jpg", DocumentType.PERIAPICAL_XRAY, "Periapikal Film (Sağ Üst Azı)", patients[1], True, "16"),
        ("demo_lab_report_p3.pdf", DocumentType.LAB_REPORT, "Biyokimya & Kan Tahlili Raporu", patients[2], False, None),
        ("demo_prescription_p4.pdf", DocumentType.PRESCRIPTION_DOCUMENT, "Reçete & Tedavi Talimatı", patients[3], True, None),
        ("demo_intraoral_photo_p5.jpg", DocumentType.INTRAORAL_PHOTO, "Ağız İçi Fotoğraf Kaydı", patients[4], True, "11-21"),
    ]

    for storage_key, doc_type, title, pat, vis, tooth in docs_to_seed:
        ex_doc = db.query(ClinicalDocument).filter(ClinicalDocument.storage_key == storage_key).first()
        if not ex_doc:
            checksum = create_demo_placeholder_file(storage_key, f"DEMO {title} for {pat.first_name} {pat.last_name}")
            db.add(
                ClinicalDocument(
                    clinic_id=clinic.id,
                    patient_id=pat.id,
                    doctor_id=doc1.id,
                    uploaded_by_user_id=doc1.user_id,
                    document_type=doc_type,
                    title=title,
                    description="Klinik değerlendirme için sisteme yüklenmiş demo belgedir.",
                    file_name=storage_key,
                    storage_key=storage_key,
                    mime_type="image/jpeg" if storage_key.endswith(".jpg") else "application/pdf",
                    file_size=1024,
                    checksum_sha256=checksum,
                    patient_visible=vis,
                    tooth_number=tooth,
                    document_date=datetime.now(timezone.utc) - timedelta(days=3),
                )
            )

    # 12. Onam Formları (Consent Templates & Patient Consents)
    consent_temps = [
        ("Genel Tedavi Aydınlatılmış Onam Formu", ConsentType.GENERAL_TREATMENT_CONSENT, "Klinik genel muayene ve diş tedavisi şartlarını kabul ediyorum."),
        ("Diş Çekimi ve Cerrahi Onam Formu", ConsentType.EXTRACTION_CONSENT, "Diş çekimi operasyon risklerini okudum ve kabul ediyorum."),
        ("KVKK ve Kişisel Veri İşleme Onayı", ConsentType.DATA_PRIVACY_CONSENT, "Kişisel verilerimin KVKK kapsamında işlenmesine onay veriyorum."),
    ]

    templates = []
    for c_name, c_type, c_content in consent_temps:
        ct = db.query(ConsentTemplate).filter(ConsentTemplate.clinic_id == clinic.id, ConsentTemplate.consent_type == c_type).first()
        if not ct:
            ct = ConsentTemplate(
                clinic_id=clinic.id,
                name=c_name,
                consent_type=c_type,
                content=c_content,
                version=1,
                is_active=True,
            )
            db.add(ct)
            db.flush()
        templates.append(ct)

    for idx, pat in enumerate(patients[:4]):
        ex_consent = db.query(PatientConsent).filter(PatientConsent.patient_id == pat.id, PatientConsent.template_id == templates[0].id).first()
        if not ex_consent:
            stat = ConsentStatus.ACCEPTED if idx < 3 else ConsentStatus.DECLINED
            db.add(
                PatientConsent(
                    clinic_id=clinic.id,
                    patient_id=pat.id,
                    template_id=templates[0].id,
                    template_version=1,
                    content_snapshot=templates[0].content,
                    status=stat,
                    accepted_at=datetime.now(timezone.utc) - timedelta(days=4) if stat == ConsentStatus.ACCEPTED else None,
                    declined_at=datetime.now(timezone.utc) - timedelta(days=4) if stat == ConsentStatus.DECLINED else None,
                    accepted_by_user_id=pat.user_id if stat == ConsentStatus.ACCEPTED else None,
                    patient_name_snapshot=f"{pat.first_name} {pat.last_name}",
                    decision_metadata=json.dumps({"ip_address": "127.0.0.1", "device": "Chrome Desktop"}),
                )
            )

    db.commit()
    print("--- Zengin Demo Veri Yüklemesi Tamamlandı! ---")
