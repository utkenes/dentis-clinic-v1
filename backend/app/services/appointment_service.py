"""
Randevu Oluşturma, Listeleme ve İptal Etme İş Mantığı Servisi.

Bu modül hasta randevu alma, randevu sorgulama ve iptal etme süreçlerini yönetir.
Veritabanı düzeyinde atomik kilitleme (FOR UPDATE) kullanarak eşzamanlı isteklerde
çift rezerve (double booking) durumunu 409 Conflict ile kesin olarak engeller.
"""

from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, DBAPIError
from fastapi import HTTPException, status

from app.models.clinic import Clinic
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.models.schedule import DoctorSchedule, DoctorTimeOff
from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.appointment import RandevuOlusturIstegi
from app.services import audit_service, notification_service

ALLOWED_TRANSITIONS = {
    AppointmentStatus.PENDING: {AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED},
    AppointmentStatus.CONFIRMED: {AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW},
    AppointmentStatus.COMPLETED: set(),
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.NO_SHOW: set(),
}


def hasta_profilini_getir(db: Session, kullanici: User) -> Patient:
    """
    Geçerli kullanıcının hasta profilini getirir.
    Hasta profili bulunamazsa 404 hatası fırlatır.
    """
    if kullanici.patient_profile:
        return kullanici.patient_profile

    hasta = db.query(Patient).filter(Patient.user_id == kullanici.id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanıcıya ait hasta profili bulunamadı.",
        )
    return hasta


def randevu_olustur(
    db: Session, kullanici: User, randevu_veri: RandevuOlusturIstegi
) -> Appointment:
    """
    Yeni bir randevu oluşturur.
    
    ÇİFT REZERVE (DOUBLE BOOKING) ÖNLEME STRATEJİSİ:
    -------------------------------------------------
    Eşzamanlı (concurrent) isteklerin aynı doktora aynı saat dilimi için randevu
    oluşturmasını önlemek amacıyla veritabanı işlem seviyesinde (transaction level)
    doktor kaydı üzerinde `with_for_update()` satır kilidi (row lock) kullanılır.
    
    Kilit altındayken çakışan randevu sayısı sorgulanır. Çakışma tespiti halinde
    işlem derhal durdurularak 409 Conflict yanıtı döndürülür.
    """
    # 1. Kullanıcının hasta olduğunu ve hasta profilini doğrula
    if kullanici.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Randevu sadece hastalar tarafından oluşturulabilir.",
        )
    hasta = hasta_profilini_getir(db, kullanici)

    # Multi-tenant kontrolü: clinic_id verilmemişse kullanıcının kliniği türetilir; verilmişse çakışma kontrol edilir
    if randevu_veri.clinic_id is None:
        randevu_veri.clinic_id = hasta.clinic_id
    elif hasta.clinic_id != randevu_veri.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait randevu oluşturamazsınız.",
        )


    # 2. Ortak Doktor ve Hizmet Uyumluluğunu Doğrula
    from app.services.clinic_service import validate_doctor_service_eligibility
    doktor, hizmet = validate_doctor_service_eligibility(
        db=db,
        clinic_id=randevu_veri.clinic_id,
        doctor_id=randevu_veri.doctor_id,
        service_id=randevu_veri.service_id,
    )

    start_dt = randevu_veri.start_datetime
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)

    # Geçmiş zaman kontrolü
    simdiki_zaman = datetime.now(timezone.utc)
    if start_dt <= simdiki_zaman:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçmiş bir zaman dilimi için randevu alınamaz.",
        )

    end_dt = start_dt + timedelta(minutes=hizmet.duration_minutes)

    try:
        # Eşzamanlı çakışmaları engellemek için doktor satırı kilitlenir
        doktor_locked = (
            db.query(Doctor)
            .filter(Doctor.id == doktor.id)
            .with_for_update()
            .first()
        )


        # Haftalık çalışma saati içinde mi kontrol et
        haftanin_gunu = start_dt.weekday()
        start_time_val = start_dt.time()
        end_time_val = end_dt.time()

        calisma_planlari = (
            db.query(DoctorSchedule)
            .filter(
                DoctorSchedule.doctor_id == doktor.id,
                DoctorSchedule.clinic_id == randevu_veri.clinic_id,
                DoctorSchedule.day_of_week == haftanin_gunu,
                DoctorSchedule.is_active == True,
            )
            .all()
        )

        plan_uygun = False
        for plan in calisma_planlari:
            if plan.start_time <= start_time_val and plan.end_time >= end_time_val:
                plan_uygun = True
                break

        if not plan_uygun:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Seçilen randevu saati doktorun çalışma saatleri dışında kalmaktadır.",
            )

        # Doktor izin kontrolü
        izin_var_mi = (
            db.query(DoctorTimeOff)
            .filter(
                DoctorTimeOff.doctor_id == doktor.id,
                DoctorTimeOff.clinic_id == randevu_veri.clinic_id,
                DoctorTimeOff.start_datetime < end_dt,
                DoctorTimeOff.end_datetime > start_dt,
            )
            .first()
        )
        if izin_var_mi:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Doktor seçilen tarih ve saat diliminde izindedir.",
            )

        # KİLİT ALTINDA ÇAKIŞAN RANDEVU KONTROLÜ
        # Doktor satırı (Doctor) transaction başında with_for_update() ile kilitlendiğinden
        # PostgreSQL'de FOR UPDATE aggregate (count) hatasını önlemek için .first() kullanılır.
        cakisan_randevu_var_mi = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == doktor.id,
                Appointment.clinic_id == randevu_veri.clinic_id,
                Appointment.status != AppointmentStatus.CANCELLED,
                Appointment.start_datetime < end_dt,
                Appointment.end_datetime > start_dt,
            )
            .first()
        )

        if cakisan_randevu_var_mi:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seçilen randevu saati dolu veya çakışan başka bir randevu bulunmaktadır.",
            )


        # Randevuyu kaydet
        yeni_randevu = Appointment(
            clinic_id=randevu_veri.clinic_id,
            patient_id=hasta.id,
            doctor_id=doktor.id,
            service_id=hizmet.id,
            start_datetime=start_dt,
            end_datetime=end_dt,
            status=AppointmentStatus.PENDING,
            notes=randevu_veri.notes,
        )
        db.add(yeni_randevu)
        db.flush()

        # Atomik Audit Kaydı
        audit_service.log_audit(
            db=db,
            clinic_id=randevu_veri.clinic_id,
            actor_user=kullanici,
            action="APPOINTMENT_CREATE",
            entity_type="appointment",
            entity_id=yeni_randevu.id,
            new_values={
                "doctor_id": yeni_randevu.doctor_id,
                "service_id": yeni_randevu.service_id,
                "start_datetime": yeni_randevu.start_datetime.isoformat(),
                "status": "PENDING",
            },
        )

        # Bildirim Kaydı
        notifications = notification_service.dispatch_appointment_event(
            db=db,
            appointment=yeni_randevu,
            event_type="created",
            title="Randevu Oluşturuldu",
            body="Randevu talebiniz başarıyla alındı.",
            custom_event_key=f"appointment:{yeni_randevu.id}:created",
        )

        try:
            db.commit()
            db.refresh(yeni_randevu)
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu randevu saati az önce başka bir hasta tarafından alındı. Lütfen başka bir saat seçin.",
            ) from e
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Randevu oluşturulurken sistemsel bir hata oluştu.",
            ) from e

        notification_service.deliver_pending_notifications(db=db, notifications=notifications)
        return yeni_randevu

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Randevu oluşturulurken sistemsel bir veritabanı hatası oluştu.",
        ) from e



def randevularimi_getir(db: Session, kullanici: User) -> List[Appointment]:
    """
    Oturum açmış hastanın kendi randevularını listeler.
    """
    hasta = hasta_profilini_getir(db, kullanici)
    return (
        db.query(Appointment)
        .filter(Appointment.patient_id == hasta.id)
        .order_by(Appointment.start_datetime.desc())
        .all()
    )


def randevu_detayini_getir(
    db: Session, kullanici: User, randevu_id: int
) -> Appointment:
    """
    Randevu detaylarını getirir.
    Hasta rolündeki kullanıcı sadece kendi randevusuna erişebilir.
    Personel / Admin kullanıcıları kendi kliniğine ait randevulara erişebilir.
    """
    randevu = db.query(Appointment).filter(Appointment.id == randevu_id).first()
    if not randevu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Randevu bulunamadı.",
        )

    if kullanici.role == UserRole.PATIENT:
        hasta = hasta_profilini_getir(db, kullanici)
        if randevu.patient_id != hasta.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Başka bir hastanın randevu detayına erişim yetkiniz yoktur.",
            )
    elif kullanici.clinic_id is not None:
        if randevu.clinic_id != kullanici.clinic_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farklı bir kliniğe ait randevu detayına erişim yetkiniz yoktur.",
            )

    return randevu


def randevu_iptal_et(
    db: Session, kullanici: User, randevu_id: int
) -> Appointment:
    """
    Hastanın kendi randevusunu iptal eder. Soft state change uygulanır.
    İptal edilen randevu zaman slotlarını serbest bırakır.
    """
    randevu = randevu_detayini_getir(db, kullanici, randevu_id)

    if randevu.status == AppointmentStatus.CANCELLED:
        return randevu  # İdempotent iptal işlemi

    # Geçiş kontrolü
    if AppointmentStatus.CANCELLED not in ALLOWED_TRANSITIONS.get(randevu.status, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Mevcut durumdaki ({randevu.status.value}) randevu iptal edilemez.",
        )

    eski_durum = randevu.status
    randevu.status = AppointmentStatus.CANCELLED
    randevu.cancelled_at = datetime.now(timezone.utc)

    # Atomik Audit Kaydı
    audit_service.log_audit(
        db=db,
        clinic_id=randevu.clinic_id,
        actor_user=kullanici,
        action="APPOINTMENT_CANCEL",
        entity_type="appointment",
        entity_id=randevu.id,
        old_values={"status": eski_durum.value},
        new_values={"status": "CANCELLED"},
    )

    # Bildirim
    notifications = notification_service.dispatch_appointment_event(
        db=db,
        appointment=randevu,
        event_type="cancelled",
        title="Randevu İptal Edildi",
        body="Randevunuz başarıyla iptal edilmiştir.",
        custom_event_key=f"appointment:{randevu.id}:cancelled",
    )


    db.commit()
    db.refresh(randevu)
    notification_service.deliver_pending_notifications(db=db, notifications=notifications)
    return randevu


def randevu_durumu_guncelle(
    db: Session, kullanici: User, randevu_id: int, yeni_durum: AppointmentStatus
) -> Appointment:
    """
    Yönetici (ADMIN) veya Klinik Personeli (STAFF) tarafından randevu durumunu günceller.
    Durum geçiş makinesi kuralları (State Machine) kesin olarak uygulanır.
    Geçersiz durum geçişlerinde 409 Conflict hatası fırlatılır.
    """
    if kullanici.role not in (UserRole.ADMIN, UserRole.STAFF):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Randevu durumunu değiştirme yetkiniz bulunmamaktadır.",
        )

    randevu = db.query(Appointment).filter(Appointment.id == randevu_id).first()
    if not randevu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Randevu bulunamadı.",
        )

    # Multi-tenant izolasyonu
    if kullanici.clinic_id != randevu.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait randevunun durumunu değiştiremezsiniz.",
        )

    eski_durum = randevu.status

    if yeni_durum == eski_durum:
        return randevu  # Idempotent

    allowed = ALLOWED_TRANSITIONS.get(eski_durum, set())
    if yeni_durum not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Geçersiz durum geçişi: '{eski_durum.value}' -> '{yeni_durum.value}'.",
        )

    randevu.status = yeni_durum
    if yeni_durum == AppointmentStatus.CANCELLED:
        randevu.cancelled_at = datetime.now(timezone.utc)

    # Atomik Audit Kaydı (Aynı DB Transaction)
    audit_service.log_audit(
        db=db,
        clinic_id=randevu.clinic_id,
        actor_user=kullanici,
        action="APPOINTMENT_STATUS_UPDATE",
        entity_type="appointment",
        entity_id=randevu.id,
        old_values={"status": eski_durum.value},
        new_values={"status": yeni_durum.value},
    )

    # Hastaya bildirim oluştur
    title_map = {
        AppointmentStatus.CONFIRMED: "Randevunuz Onaylandı",
        AppointmentStatus.COMPLETED: "Randevunuz Tamamlandı",
        AppointmentStatus.CANCELLED: "Randevunuz İptal Edildi",
        AppointmentStatus.NO_SHOW: "Randevunuza Gelinmedi",
    }
    title = title_map.get(yeni_durum, "Randevu Durumu Güncellendi")
    body = f"Diş randevunuzun yeni durumu: {yeni_durum.value}"
    notifications = notification_service.dispatch_appointment_event(
        db=db,
        appointment=randevu,
        event_type=yeni_durum.value.lower(),
        title=title,
        body=body,
        custom_event_key=f"appointment:{randevu.id}:{yeni_durum.value.lower()}",
    )


    db.commit()
    db.refresh(randevu)
    notification_service.deliver_pending_notifications(db=db, notifications=notifications)
    return randevu


def klinik_randevularini_getir(
    db: Session,
    klinik_id: int,
    tarih: Optional[str] = None,
    doktor_id: Optional[int] = None,
    status: Optional[AppointmentStatus] = None,
) -> List[Appointment]:
    """
    Kliniğe ait randevuları filtre parametreleri ile listeler (Personel / Admin).
    Multi-tenant izolasyonu: Sadece belirtilen klinik_id'ye ait randevular döner.
    """
    query = db.query(Appointment).filter(Appointment.clinic_id == klinik_id)

    if tarih:
        # tarih dizesi "YYYY-MM-DD" formatında olabilir
        try:
            secilen_tarih = datetime.strptime(tarih, "%Y-%m-%d").date()
            query = query.filter(func.date(Appointment.start_datetime) == secilen_tarih)
        except ValueError:
            pass

    if doktor_id:
        query = query.filter(Appointment.doctor_id == doktor_id)

    if status:
        query = query.filter(Appointment.status == status)

    return query.order_by(Appointment.start_datetime.desc()).all()


def get_calendar_events(
    db: Session,
    clinic_id: int,
    start_dt: datetime,
    end_dt: datetime,
    doctor_id: Optional[int] = None,
    service_id: Optional[int] = None,
    room_id: Optional[int] = None,
    status_filter: Optional[AppointmentStatus] = None,
) -> List[dict]:
    """
    Range-bound takvim randevularını getirir.
    Maksimum aralık 62 gün ile sınırlandırılmıştır.
    """
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=timezone.utc)

    if start_dt >= end_dt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Başlangıç tarihi bitiş tarihinden önce olmalıdır.",
        )

    if (end_dt - start_dt).days > 62:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Takvim aralığı maksimum 62 gün olabilir.",
        )

    query = db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.start_datetime >= start_dt,
        Appointment.start_datetime <= end_dt,
    )

    if doctor_id:
        query = query.filter(Appointment.doctor_id == doctor_id)
    if service_id:
        query = query.filter(Appointment.service_id == service_id)
    if room_id:
        query = query.filter(Appointment.treatment_room_id == room_id)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)

    appts = query.order_by(Appointment.start_datetime.asc()).all()

    events = []
    for app in appts:
        p_name = f"{app.patient.first_name} {app.patient.last_name}" if app.patient else "Hasta"
        d_name = f"Dr. {app.doctor.first_name} {app.doctor.last_name}" if app.doctor else "Doktor"
        s_name = app.service.name if app.service else "Hizmet"
        r_name = app.treatment_room.name if app.treatment_room else None

        events.append({
            "id": app.id,
            "clinic_id": app.clinic_id,
            "patient_id": app.patient_id,
            "patient_name": p_name,
            "doctor_id": app.doctor_id,
            "doctor_name": d_name,
            "service_id": app.service_id,
            "service_name": s_name,
            "room_id": app.treatment_room_id,
            "room_name": r_name,
            "start": app.start_datetime,
            "end": app.end_datetime,
            "status": app.status,
        })
    return events

