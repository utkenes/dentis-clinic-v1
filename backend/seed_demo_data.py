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
from app.models.treatment_room import TreatmentRoom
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

    # 7.5. Tedavi Odaları ve Koltuklar (Treatment Rooms)
    rooms_data = [
        ("Koltuk 1", "K-01", "POLICLINIC", "Genel muayene ve dolgu koltuğu"),
        ("Koltuk 2", "K-02", "POLICLINIC", "Endodonti ve protez koltuğu"),
        ("Cerrahi Oda", "C-01", "SURGERY", "Çekim ve implant ameliyathanesi"),
        ("Röntgen Odası", "R-01", "IMAGING", "Panoramik ve periapikal röntgen"),
    ]
    treatment_rooms = []
    for r_name, r_code, r_type, r_notes in rooms_data:
        t_room = db.query(TreatmentRoom).filter(TreatmentRoom.clinic_id == clinic.id, TreatmentRoom.name == r_name).first()
        if not t_room:
            t_room = TreatmentRoom(
                clinic_id=clinic.id,
                name=r_name,
                code=r_code,
                room_type=r_type,
                notes=r_notes,
                is_active=True,
            )
            db.add(t_room)
            db.flush()
        treatment_rooms.append(t_room)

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
        (9, 0, 0, 0, 9, 0, AppointmentStatus.ARRIVED, "Bugünkü sabah muayenesi - Resepsiyona geldi."),
        (10, 1, 0, 0, 10, 0, AppointmentStatus.WAITING, "Endodonti değerlendirmesi - Bekleme salonunda."),
        (11, 2, 6, 0, 11, 30, AppointmentStatus.IN_TREATMENT, "İmplant dikiş kontrolü - Koltuk 1'de işlemde."),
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

    # 13. Phase 14 Data: Bakım Talimat Şablonları (PostTreatmentInstructionTemplate)
    from app.models.instruction import PostTreatmentInstructionTemplate, PatientInstruction
    from app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
    from app.models.dental_lab import DentalLab, LabJob, LabJobType, LabJobStatus
    from app.models.recall_task import Recall, RecallType, RecallStatus, ClinicalTask, TaskStatus, PriorityLevel

    inst_templates_seed = [
        ("Diş Çekimi Sonrası Bakım Talimatı", "EXTRACTION", "1. İlk 2 saat gazlı bezi ısırmaya devam ediniz.\n2. Tükürmeyiniz ve çalkalamayınız.\n3. Sıcak yiyecek ve içeceklerden kaçınınız.\n4. Ağrı durumunda önerilen ağrı kesiciyi kullanınız."),
        ("Kanal Tedavisi Sonrası Kullanım Talimatı", "ROOT_CANAL", "1. Anestezi geçene kadar çiğneme yapmayınız.\n2. Tedavili diş tarafında sert gıdalar kırmayınız.\n3. Hafif hassasiyet normaldir."),
        ("İmplant Cerrahi Sonrası Bakım Rehberi", "IMPLANT", "1. Operasyon bölgesine dışarıdan buz presi uygulayınız.\n2. Verilen antibiyotik ve gargara reçetesini düzenli kullanınız.\n3. Sigara ve alkol tüketmeyiniz."),
    ]
    db_inst_templates = []
    for t_title, t_proc, t_cont in inst_templates_seed:
        ex_it = db.query(PostTreatmentInstructionTemplate).filter(
            PostTreatmentInstructionTemplate.clinic_id == clinic.id,
            PostTreatmentInstructionTemplate.title == t_title,
        ).first()
        if not ex_it:
            ex_it = PostTreatmentInstructionTemplate(
                clinic_id=clinic.id,
                title=t_title,
                procedure_type=t_proc,
                content=t_cont,
                is_active=True,
                created_by_user_id=doc1.user_id,
            )
            db.add(ex_it)
            db.flush()
        db_inst_templates.append(ex_it)

    # 14. Phase 14 Data: Reçeteler (Prescriptions & PrescriptionItems)
    ex_rx = db.query(Prescription).filter(Prescription.clinic_id == clinic.id).first()
    if not ex_rx:
        rx1 = Prescription(
            clinic_id=clinic.id,
            patient_id=patients[0].id,
            doctor_id=doc1.id,
            created_by_user_id=doc1.user_id,
            status=PrescriptionStatus.ISSUED,
            notes="Diş çekimi sonrası enfeksiyon önleyici reçete.",
            issued_at=datetime.now(timezone.utc) - timedelta(days=2),
        )
        db.add(rx1)
        db.flush()
        db.add_all([
            PrescriptionItem(prescription_id=rx1.id, medication_name="Amoxicillin 1000 mg", dosage="1000 mg", route="oral", frequency="2x daily", duration="7 days", instructions="Yemeklerden sonra", sort_order=0),
            PrescriptionItem(prescription_id=rx1.id, medication_name="Paracetamol 500 mg", dosage="500 mg", route="oral", frequency="3x daily", duration="3 days", instructions="Ağrı durumunda", sort_order=1),
        ])

        rx2 = Prescription(
            clinic_id=clinic.id,
            patient_id=patients[1].id,
            doctor_id=doc1.id,
            created_by_user_id=doc1.user_id,
            status=PrescriptionStatus.DRAFT,
            notes="Kanal tedavisi hazırlık taslağı.",
        )
        db.add(rx2)
        db.flush()
        db.add(PrescriptionItem(prescription_id=rx2.id, medication_name="Ibuprofen 400 mg", dosage="400 mg", route="oral", frequency="2x daily", duration="5 days", instructions="Tok karnına", sort_order=0))

    # 15. Phase 14 Data: Hastaya Tanımlı Bakım Talimatları (PatientInstructions)
    ex_pi = db.query(PatientInstruction).filter(PatientInstruction.clinic_id == clinic.id).first()
    if not ex_pi and db_inst_templates:
        db.add(
            PatientInstruction(
                clinic_id=clinic.id,
                patient_id=patients[0].id,
                doctor_id=doc1.id,
                template_id=db_inst_templates[0].id,
                title=db_inst_templates[0].title,
                content_snapshot=db_inst_templates[0].content,
                issued_at=datetime.now(timezone.utc) - timedelta(days=2),
                created_by_user_id=doc1.user_id,
            )
        )

    # 16. Phase 14 Data: Dental Laboratuvarlar (DentalLabs)
    lab_seeds = [
        ("DentArt Protez & Zirkonyum Lab", "Murat Usta", "02125551234", "info@dentartlab.com", "Kadıköy / İstanbul"),
        ("ProEstetik Dental Laboratuvarı", "Ahmet Bey", "02164449876", "siparis@proestetiklab.com", "Ataşehir / İstanbul"),
    ]
    db_labs = []
    for l_name, l_contact, l_phone, l_email, l_addr in lab_seeds:
        ex_l = db.query(DentalLab).filter(DentalLab.clinic_id == clinic.id, DentalLab.name == l_name).first()
        if not ex_l:
            ex_l = DentalLab(
                clinic_id=clinic.id,
                name=l_name,
                contact_name=l_contact,
                phone=l_phone,
                email=l_email,
                address=l_addr,
                is_active=True,
            )
            db.add(ex_l)
            db.flush()
        db_labs.append(ex_l)

    # 17. Phase 14 Data: Laboratuvar İşleri (LabJobs with state machine & derived overdue test)
    ex_lj = db.query(LabJob).filter(LabJob.clinic_id == clinic.id).first()
    if not ex_lj and db_labs:
        today_d = date.today()
        # Job 1: In progress and OVERDUE (expected return date was yesterday)
        db.add(
            LabJob(
                clinic_id=clinic.id,
                patient_id=patients[0].id,
                doctor_id=doc1.id,
                lab_id=db_labs[0].id,
                job_type=LabJobType.CROWN,
                status=LabJobStatus.SENT_TO_LAB,
                tooth_numbers="11,12",
                material="Zirconia",
                shade="A2",
                notes="Estetik zirkonyum kaplama. Estetik ön bölge.",
                sent_at=datetime.now(timezone.utc) - timedelta(days=5),
                expected_return_date=today_d - timedelta(days=2),  # Derived overdue = True
                created_by_user_id=doc1.user_id,
            )
        )
        # Job 2: Ready for patient
        db.add(
            LabJob(
                clinic_id=clinic.id,
                patient_id=patients[1].id,
                doctor_id=doc1.id,
                lab_id=db_labs[1].id,
                job_type=LabJobType.IMPLANT_PROSTHESIS,
                status=LabJobStatus.READY_FOR_PATIENT,
                tooth_numbers="46",
                material="Titanium / Porcelain",
                shade="A3",
                notes="İmplant üstü porselen kron.",
                sent_at=datetime.now(timezone.utc) - timedelta(days=10),
                returned_at=datetime.now(timezone.utc) - timedelta(days=1),
                expected_return_date=today_d - timedelta(days=1),
                created_by_user_id=doc1.user_id,
            )
        )
        # Job 3: Delivered
        db.add(
            LabJob(
                clinic_id=clinic.id,
                patient_id=patients[2].id,
                doctor_id=doc1.id,
                lab_id=db_labs[0].id,
                job_type=LabJobType.NIGHT_GUARD,
                status=LabJobStatus.DELIVERED,
                tooth_numbers="Alt Çene",
                material="Hard/Soft Acrylic",
                notes="Bruksizm gece plağı.",
                sent_at=datetime.now(timezone.utc) - timedelta(days=15),
                returned_at=datetime.now(timezone.utc) - timedelta(days=5),
                delivered_at=datetime.now(timezone.utc) - timedelta(days=4),
                expected_return_date=today_d - timedelta(days=5),
                created_by_user_id=doc1.user_id,
            )
        )

    # 18. Phase 14 Data: Kontrol ve Takip (Recalls)
    ex_rec = db.query(Recall).filter(Recall.clinic_id == clinic.id).first()
    if not ex_rec:
        today_d = date.today()
        # Recall 1: Open, due today
        db.add(
            Recall(
                clinic_id=clinic.id,
                patient_id=patients[0].id,
                doctor_id=doc1.id,
                recall_type=RecallType.POST_EXTRACTION,
                due_date=today_d,
                status=RecallStatus.OPEN,
                priority=PriorityLevel.HIGH,
                notes="Çekim sonrası yara iyileşmesi kontrolü.",
                created_by_user_id=doc1.user_id,
            )
        )
        # Recall 2: Scheduled with linked appointment
        if created_appointments:
            db.add(
                Recall(
                    clinic_id=clinic.id,
                    patient_id=patients[1].id,
                    doctor_id=doc1.id,
                    appointment_id=created_appointments[0].id,
                    recall_type=RecallType.ROUTINE_CHECKUP,
                    due_date=today_d + timedelta(days=7),
                    status=RecallStatus.SCHEDULED,
                    priority=PriorityLevel.NORMAL,
                    notes="6 aylık rutin kontrol ve detertraj.",
                    created_by_user_id=doc1.user_id,
                )
            )

    admin_user = db.query(User).filter(User.clinic_id == clinic.id, User.role == UserRole.ADMIN).first()
    creator_id = admin_user.id if admin_user else doc1.user_id

    # 19. Phase 14 Data: Klinik Görevler (ClinicalTasks)
    ex_task = db.query(ClinicalTask).filter(ClinicalTask.clinic_id == clinic.id).first()
    if not ex_task:
        today_d = date.today()
        db.add(
            ClinicalTask(
                clinic_id=clinic.id,
                patient_id=patients[0].id,
                doctor_id=doc1.id,
                assigned_user_id=doc1.user_id,
                title="Panoramik Röntgen Değerlendirmesi",
                description="Hastanın 18-28 gömülü 20 yaş dişi durumunu değerlendiriniz.",
                status=TaskStatus.OPEN,
                priority=PriorityLevel.HIGH,
                due_date=today_d,
                created_by_user_id=creator_id,
            )
        )
        db.add(
            ClinicalTask(
                clinic_id=clinic.id,
                patient_id=patients[1].id,
                assigned_user_id=staff1_user.id,
                title="Protez Lab Sonucu Takibi",
                description="DentArt lab ile görüşülüp zirkonyum provanın teslimatı teyit edilecek.",
                status=TaskStatus.IN_PROGRESS,
                priority=PriorityLevel.NORMAL,
                due_date=today_d + timedelta(days=1),
                created_by_user_id=doc1.user_id,
            )
        )

    db.commit()
    print("--- Zengin Demo Veri Yüklemesi Tamamlandı! ---")
