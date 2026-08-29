"""
Doktor Hızlı Randevu ve Hasta İşlemleri İş Mantığı Servisi.
"""

from datetime import date, time, datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from fastapi import HTTPException, status

from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.schemas.doctor_quick_appointment import (
    QuickPatientCreate,
    DoctorQuickAppointmentCreate,
    DoctorQuickAppointmentResponse,
)
from app.services import availability_service, audit_service, notification_service


def search_clinic_patients(db: Session, doctor: Doctor, query_str: str) -> List[Patient]:
    """
    Doktorun bağlı olduğu klinik özelinde ad, soyad, telefon veya e-postaya göre hasta arar.
    """
    if not query_str or not query_str.strip():
        return (
            db.query(Patient)
            .filter(Patient.clinic_id == doctor.clinic_id)
            .order_by(Patient.created_at.desc())
            .limit(20)
            .all()
        )

    q = f"%{query_str.strip()}%"
    return (
        db.query(Patient)
        .filter(
            Patient.clinic_id == doctor.clinic_id,
            or_(
                Patient.first_name.ilike(q),
                Patient.last_name.ilike(q),
                Patient.phone.ilike(q),
                Patient.email.ilike(q),
            ),
        )
        .order_by(Patient.first_name.asc())
        .limit(30)
        .all()
    )


def quick_create_patient(db: Session, doctor: Doctor, payload: QuickPatientCreate) -> Patient:
    """
    Doktor portalından hızlı hasta kaydı oluşturur.
    Telefon veya e-posta eşleşmesi varsa çakışmayı tespit eder.
    Her hasta kaydı için ilişkili User hesabı oluşturulur.
    """
    if payload.phone:
        mevcut_telefon = (
            db.query(Patient)
            .filter(Patient.clinic_id == doctor.clinic_id, Patient.phone == payload.phone.strip())
            .first()
        )
        if mevcut_telefon:
            return mevcut_telefon

    if payload.email:
        mevcut_email = (
            db.query(Patient)
            .filter(Patient.clinic_id == doctor.clinic_id, Patient.email == str(payload.email).strip())
            .first()
        )
        if mevcut_email:
            return mevcut_email

    from uuid import uuid4
    from app.models.user import User, UserRole
    from app.core.security import sifre_hashle

    patient_email = str(payload.email).strip() if payload.email else f"patient_{uuid4().hex[:8]}@quickpatient.local"

    # Hasta için arka planda PATIENT hesabı oluştur
    yeni_kullanici = User(
        clinic_id=doctor.clinic_id,
        email=patient_email,
        password_hash=sifre_hashle(uuid4().hex),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db.add(yeni_kullanici)
    db.flush()

    yeni_hasta = Patient(
        clinic_id=doctor.clinic_id,
        user_id=yeni_kullanici.id,
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone.strip(),
        email=patient_email,
    )
    db.add(yeni_hasta)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=doctor.user,
        action="DOCTOR_QUICK_PATIENT_CREATE",
        entity_type="patient",
        entity_id=yeni_hasta.id,
        new_values={
            "doctor_id": doctor.id,
            "patient_name": f"{yeni_hasta.first_name} {yeni_hasta.last_name}",
            "phone": yeni_hasta.phone,
        },
    )

    db.commit()
    db.refresh(yeni_hasta)
    return yeni_hasta


def get_doctor_availability(
    db: Session, doctor: Doctor, target_date: date, service_id: int
) -> List[dict]:
    """
    Giriş yapmış doktor için merkezi randevu motoru üzerinden uygun saat dilimlerini hesaplar.
    """
    # Hizmet kontrolü
    hizmet = (
        db.query(Service)
        .filter(Service.id == service_id, Service.clinic_id == doctor.clinic_id, Service.is_active == True)
        .first()
    )
    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geçerli hizmet bulunamadı veya pasif durumda.",
        )

    # Doktor-hizmet eşleşmesi kontrolü (eğer eşleşmeler tanımlıysa)
    if doctor.services and hizmet not in doctor.services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen hizmet bu doktorun uzmanlık/hizmet listesinde yer almıyor.",
        )

    yanit = availability_service.uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=doctor.clinic_id,
        doktor_id=doctor.id,
        hizmet_id=service_id,
        hedef_tarih=target_date,
    )

    return [
        {
            "start_time": slot.start_datetime.strftime("%H:%M"),
            "end_time": slot.end_datetime.strftime("%H:%M"),
            "is_available": True,
        }
        for slot in yanit.slots
    ]


def create_quick_appointment(
    db: Session, doctor: Doctor, payload: DoctorQuickAppointmentCreate
) -> DoctorQuickAppointmentResponse:
    """
    Giriş yapmış doktor adına hızlı randevu oluşturur.
    Kullanıcı kimliği ve klinik aidiyeti kesinlikle sunucu tarafındaki doğrulanmış doktor nesnesinden türetilir.
    """
    # 1. Hasta İzolasyon Kontrolü
    hasta = (
        db.query(Patient)
        .filter(Patient.id == payload.patient_id, Patient.clinic_id == doctor.clinic_id)
        .first()
    )
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı veya bu kliniğe ait değil.",
        )

    # 2. Hizmet İzolasyon Kontrolü
    hizmet = (
        db.query(Service)
        .filter(Service.id == payload.service_id, Service.clinic_id == doctor.clinic_id, Service.is_active == True)
        .first()
    )
    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geçerli hizmet bulunamadı.",
        )

    if doctor.services and hizmet not in doctor.services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen hizmet doktor tarafından sunulmamaktadır.",
        )

    # 3. Başlangıç ve Bitiş Saatlerini Hesapla
    try:
        if isinstance(payload.start_time, time):
            baslangic_saat = payload.start_time
        else:
            baslangic_saat = datetime.strptime(payload.start_time, "%H:%M").time()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz saat formatı. 'HH:MM' bekleniyor.",
        )

    dt_start = datetime.combine(payload.date, baslangic_saat)
    dt_end = dt_start + timedelta(minutes=hizmet.duration_minutes)
    bitis_saat = dt_end.time()

    # 4. Çakışma & Müsaitlik Kontrolü
    yanit = availability_service.uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=doctor.clinic_id,
        doktor_id=doctor.id,
        hizmet_id=payload.service_id,
        hedef_tarih=payload.date,
    )

    uygun_saat_strings = [slot.start_datetime.strftime("%H:%M") for slot in yanit.slots]
    istenen_saat_str = baslangic_saat.strftime("%H:%M")

    if istenen_saat_str not in uygun_saat_strings:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Seçilen saat dilimi doktorun çalışma programı, izinleri veya mevcut randevuları ile çakışmaktadır.",
        )

    # 5. Randevu Kaydını Oluştur
    yeni_randevu = Appointment(
        clinic_id=doctor.clinic_id,
        doctor_id=doctor.id,
        patient_id=hasta.id,
        service_id=hizmet.id,
        start_datetime=dt_start,
        end_datetime=dt_end,
        status=AppointmentStatus.PENDING,
        notes=payload.notes,
    )
    db.add(yeni_randevu)
    db.flush()

    # 6. Dinamik Intake Durumu Çözümleme (NOT_STARTED)
    intake_record = (
        db.query(PatientIntake)
        .filter(PatientIntake.appointment_id == yeni_randevu.id)
        .first()
    )
    derived_intake_status = intake_record.status if intake_record else IntakeStatus.NOT_STARTED

    # 7. Hasta Bildirimi (Deterministik event_key ile)
    event_key = f"appointment_created_doctor_quick_{yeni_randevu.id}"
    if hasta.user_id:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=doctor.clinic_id,
            user_id=hasta.user_id,
            title="Yeni Randevunuz Oluşturuldu",
            body=f"Sayın {hasta.first_name} {hasta.last_name}, {payload.date.strftime('%d.%m.%Y')} {baslangic_saat.strftime('%H:%M')} tarihine randevunuz oluşturulmuştur.",
            appointment_id=yeni_randevu.id,
            event_key=event_key,
        )

    # 8. Audit Log Kaydı (Atomik işlem içinde)
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=doctor.user,
        action="DOCTOR_QUICK_APPOINTMENT_CREATE",
        entity_type="appointment",
        entity_id=yeni_randevu.id,
        new_values={
            "doctor_id": doctor.id,
            "patient_id": hasta.id,
            "service_id": hizmet.id,
            "date": str(payload.date),
            "start_time": str(baslangic_saat),
            "end_time": str(bitis_saat),
        },
    )

    db.commit()
    db.refresh(yeni_randevu)

    return DoctorQuickAppointmentResponse(
        id=yeni_randevu.id,
        clinic_id=yeni_randevu.clinic_id,
        doctor_id=yeni_randevu.doctor_id,
        patient_id=yeni_randevu.patient_id,
        service_id=yeni_randevu.service_id,
        date=yeni_randevu.start_datetime.date(),
        start_time=yeni_randevu.start_datetime.time(),
        end_time=yeni_randevu.end_datetime.time(),
        status=yeni_randevu.status.value,
        intake_status=derived_intake_status,
        notes=yeni_randevu.notes,
        created_at=yeni_randevu.created_at,
    )
