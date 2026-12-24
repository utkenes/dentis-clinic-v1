"""
Doktor Portalı Servis Modülü.

Doktor paneli metrikleri, randevu yönetimi, randevu erteleme (reschedule),
izin süreçleri (time-off), hasta özeti ve profil yönetimi mantığını barındırır.
"""

from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.schedule import DoctorSchedule, DoctorTimeOff, TimeOffStatus
from app.models.service import Service
from app.schemas.doctor_portal import (
    DoctorDashboardResponse,
    TimeOffRequestResponse,
    DoctorScheduleResponse,
    DoctorProfileResponse,
    PatientQuickViewResponse,
)
from app.schemas.appointment import RandevuCevabi
from app.services.availability_service import uygun_randevu_saatlerini_getir
from app.services.appointment_service import randevu_durumu_guncelle
from app.services import audit_service, notification_service


def get_doctor_dashboard(db: Session, doctor: Doctor) -> DoctorDashboardResponse:
    """
    Doktor paneli özet göstergelerini hesaplar.
    """
    bugun = date.today()
    gun_baslangic = datetime.combine(bugun, time.min).replace(tzinfo=timezone.utc)
    gun_bitis = datetime.combine(bugun, time.max).replace(tzinfo=timezone.utc)
    simdi = datetime.now(timezone.utc)

    # Bugünün toplam randevu sayısı
    today_count = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.start_datetime >= gun_baslangic,
            Appointment.start_datetime <= gun_bitis,
        )
        .scalar()
        or 0
    )

    # Gelecek aktif randevular
    upcoming_count = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.start_datetime >= simdi,
            Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]),
        )
        .scalar()
        or 0
    )

    # Tamamlanan (Bugün)
    completed_today = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.start_datetime >= gun_baslangic,
            Appointment.start_datetime <= gun_bitis,
            Appointment.status == AppointmentStatus.COMPLETED,
        )
        .scalar()
        or 0
    )

    # İptal edilen (Bugün)
    cancelled_today = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.start_datetime >= gun_baslangic,
            Appointment.start_datetime <= gun_bitis,
            Appointment.status == AppointmentStatus.CANCELLED,
        )
        .scalar()
        or 0
    )

    # Gelmedi (No-Show) toplamı
    no_show_count = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.status == AppointmentStatus.NO_SHOW,
        )
        .scalar()
        or 0
    )

    # Bir sonraki randevu
    next_app = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.start_datetime >= simdi,
            Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]),
        )
        .order_by(Appointment.start_datetime.asc())
        .first()
    )

    # Bekleyen izin talepleri
    pending_time_offs_db = (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.doctor_id == doctor.id,
            DoctorTimeOff.clinic_id == doctor.clinic_id,
            DoctorTimeOff.status == TimeOffStatus.PENDING,
        )
        .order_by(DoctorTimeOff.created_at.desc())
        .all()
    )
    pending_time_offs = [format_time_off_response(db, to) for to in pending_time_offs_db]

    # Gelecek onaylı izinler
    approved_time_offs_db = (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.doctor_id == doctor.id,
            DoctorTimeOff.clinic_id == doctor.clinic_id,
            DoctorTimeOff.status == TimeOffStatus.APPROVED,
            DoctorTimeOff.end_datetime >= simdi,
        )
        .order_by(DoctorTimeOff.start_datetime.asc())
        .all()
    )
    upcoming_approved = [format_time_off_response(db, to) for to in approved_time_offs_db]

    return DoctorDashboardResponse(
        today_appointment_count=today_count,
        upcoming_appointment_count=upcoming_count,
        completed_today_count=completed_today,
        cancelled_today_count=cancelled_today,
        no_show_count=no_show_count,
        next_appointment=RandevuCevabi.model_validate(next_app) if next_app else None,
        pending_time_off_requests=pending_time_offs,
        upcoming_approved_time_off=upcoming_approved,
    )


def get_doctor_appointments(
    db: Session,
    doctor: Doctor,
    date_val: Optional[date] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    status_val: Optional[str] = None,
) -> List[Appointment]:
    """
    Doktorun randevularını filtreleyerek getirir.
    """
    query = db.query(Appointment).filter(
        Appointment.doctor_id == doctor.id,
        Appointment.clinic_id == doctor.clinic_id,
    )

    if date_val:
        baslangic = datetime.combine(date_val, time.min).replace(tzinfo=timezone.utc)
        bitis = datetime.combine(date_val, time.max).replace(tzinfo=timezone.utc)
        query = query.filter(Appointment.start_datetime >= baslangic, Appointment.start_datetime <= bitis)

    if date_from:
        baslangic = datetime.combine(date_from, time.min).replace(tzinfo=timezone.utc)
        query = query.filter(Appointment.start_datetime >= baslangic)

    if date_to:
        bitis = datetime.combine(date_to, time.max).replace(tzinfo=timezone.utc)
        query = query.filter(Appointment.start_datetime <= bitis)

    if status_val:
        query = query.filter(Appointment.status == status_val)

    return query.order_by(Appointment.start_datetime.asc()).all()


def get_doctor_appointment_detail(db: Session, doctor: Doctor, appointment_id: int) -> Appointment:
    """
    Doktorun kendi randevu detayını getirir. Yetkisiz erişimde 404 döndürür.
    """
    app = (
        db.query(Appointment)
        .filter(
            Appointment.id == appointment_id,
            Appointment.doctor_id == doctor.id,
            Appointment.clinic_id == doctor.clinic_id,
        )
        .first()
    )
    if not app:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Randevu bulunamadı veya bu randevuya erişim yetkiniz yok.",
        )
    return app


def update_doctor_appointment_status(
    db: Session,
    doctor: Doctor,
    appointment_id: int,
    target_status: str,
    reason: Optional[str] = None,
    actor_user_id: int = None,
) -> Appointment:
    """
    Doktor randevu durumunu günceller (COMPLETED, NO_SHOW, CANCELLED).
    """
    from app.services.appointment_service import ALLOWED_TRANSITIONS

    app = get_doctor_appointment_detail(db, doctor, appointment_id)
    actor_user = db.query(User).filter(User.id == actor_user_id).first() if actor_user_id else None

    try:
        yeni_enum_durum = AppointmentStatus(target_status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Geçersiz randevu durumu: {target_status}",
        )

    # State Machine geçiş kontrolü
    allowed = ALLOWED_TRANSITIONS.get(app.status, set())
    if yeni_enum_durum not in allowed and app.status != yeni_enum_durum:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Mevcut ({app.status.value}) durumundaki randevu ({yeni_enum_durum.value}) durumuna geçirilemez.",
        )

    eski_durum_str = app.status.value if hasattr(app.status, "value") else str(app.status)
    app.status = yeni_enum_durum

    if yeni_enum_durum == AppointmentStatus.CANCELLED:
        app.cancelled_at = datetime.now(timezone.utc)
        if reason:
            app.notes = f"[Doktor İptal Sebebi: {reason}] {app.notes or ''}".strip()

    db.flush()

    # Audit Log ekle
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action=f"DOCTOR_APPOINTMENT_STATUS_{target_status}",
        entity_type="APPOINTMENT",
        entity_id=app.id,
        old_values={"status": eski_durum_str},
        new_values={"status": target_status, "reason": reason},
    )

    # İptal durumunda hastaya bildirim gönder
    if yeni_enum_durum == AppointmentStatus.CANCELLED and app.patient:
        try:
            notification_service.create_patient_notification(
                db=db,
                clinic_id=doctor.clinic_id,
                patient_id=app.patient_id,
                title="Randevunuz İptal Edildi",
                message=f"Doktorunuz Dr. {doctor.first_name} {doctor.last_name} tarafından randevunuz iptal edilmiştir. Sebep: {reason or 'Belirtilmedi'}",
                channel="IN_APP",
                event_key=f"appointment:{app.id}:cancelled_by_doctor:{int(datetime.now().timestamp())}",
            )
        except Exception:
            pass  # Bildirim hatası randevu durumunu bozmasın

    db.commit()
    db.refresh(app)
    return app


def reschedule_doctor_appointment(
    db: Session,
    doctor: Doctor,
    appointment_id: int,
    target_date_str: str,
    target_start_time_str: str,
    reason: Optional[str] = None,
    actor_user_id: int = None,
) -> Appointment:
    """
    Doktorun randevusunu yeniden planlar (Reschedule).
    """
    app = get_doctor_appointment_detail(db, doctor, appointment_id)
    actor_user = db.query(User).filter(User.id == actor_user_id).first() if actor_user_id else None

    try:
        hedef_tarih = date.fromisoformat(target_date_str)
        t_saat, t_dakika = map(int, target_start_time_str.split(":"))
        hedef_baslangic_saat = time(t_saat, t_dakika)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz tarih veya saat formatı (YYYY-MM-DD ve HH:MM bekleniyor).",
        )

    # Uygunluk motoru kullanarak müsait slotları hesapla (mevcut randevu ID'sini hariç tutarak)
    musaittik = uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=doctor.clinic_id,
        doktor_id=doctor.id,
        hizmet_id=app.service_id,
        hedef_tarih=hedef_tarih,
        exclude_appointment_id=app.id,
    )

    hedef_baslangic_dt = datetime.combine(hedef_tarih, hedef_baslangic_saat).replace(tzinfo=timezone.utc)
    hedef_bitis_dt = hedef_baslangic_dt + timedelta(minutes=musaittik.duration_minutes)

    # Seçilen slotun hesaplanan uygun slotlar arasında olduğunu doğrula
    slot_uygun = False
    for slot in musaittik.slots:
        slot_start = slot.start_datetime.replace(tzinfo=timezone.utc) if slot.start_datetime.tzinfo is None else slot.start_datetime
        if slot_start == hedef_baslangic_dt:
            slot_uygun = True
            break

    if not slot_uygun:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Seçilen tarih ve saat dilimi doktor takviminde uygun veya müsait değildir.",
        )

    # Eski değerleri sakla
    old_date = app.start_datetime.strftime("%Y-%m-%d")
    old_start_time = app.start_datetime.strftime("%H:%M")
    old_end_time = app.end_datetime.strftime("%H:%M")

    # Randevu saatlerini güncelle
    app.start_datetime = hedef_baslangic_dt
    app.end_datetime = hedef_bitis_dt
    if reason:
        app.notes = f"[Randevu Ertelendi: {reason}] {app.notes or ''}".strip()

    db.flush()

    # Audit Log ekle (aynı veritabanı işleminde)
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="DOCTOR_APPOINTMENT_RESCHEDULED",
        entity_type="APPOINTMENT",
        entity_id=app.id,
        old_values={
            "old_date": old_date,
            "old_start_time": old_start_time,
            "old_end_time": old_end_time,
        },
        new_values={
            "new_date": target_date_str,
            "new_start_time": target_start_time_str,
            "new_end_time": hedef_bitis_dt.strftime("%H:%M"),
            "reason": reason,
        },
    )

    # Hasta bildirimini tetikle
    if app.patient:
        try:
            ts_ver = int(datetime.now().timestamp())
            notification_service.create_patient_notification(
                db=db,
                clinic_id=doctor.clinic_id,
                patient_id=app.patient_id,
                title="Randevunuz Yeniden Planlandı",
                message=f"Randevunuz yeni bir tarihe ertelendi: {target_date_str} {target_start_time_str}. Doktor: Dr. {doctor.first_name} {doctor.last_name}",
                channel="IN_APP",
                event_key=f"appointment:{app.id}:rescheduled:{ts_ver}",
            )
        except Exception:
            pass

    db.commit()
    db.refresh(app)
    return app


def create_time_off_request(
    db: Session,
    doctor: Doctor,
    start_at: datetime,
    end_at: datetime,
    reason: Optional[str] = None,
    actor_user_id: int = None,
) -> DoctorTimeOff:
    """
    Doktor için yeni izin talebi oluşturur (Statü: PENDING).
    """
    if start_at >= end_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="İzin başlangıç tarihi bitiş tarihinden önce olmalıdır.",
        )

    actor_user = db.query(User).filter(User.id == actor_user_id).first() if actor_user_id else None
    start_dt = start_at.replace(tzinfo=timezone.utc) if start_at.tzinfo is None else start_at
    end_dt = end_at.replace(tzinfo=timezone.utc) if end_at.tzinfo is None else end_at

    time_off = DoctorTimeOff(
        clinic_id=doctor.clinic_id,
        doctor_id=doctor.id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        reason=reason,
        status=TimeOffStatus.PENDING,
    )
    db.add(time_off)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="TIME_OFF_REQUESTED",
        entity_type="DOCTOR_TIME_OFF",
        entity_id=time_off.id,
        new_values={
            "doctor_id": doctor.id,
            "start_datetime": start_dt.isoformat(),
            "end_datetime": end_dt.isoformat(),
            "reason": reason,
        },
    )

    # Aynı klinikteki ADMIN kullanıcılarına uygulama içi (IN_APP) bildirim gönder
    from app.services import notification_service
    from app.models.notification import NotificationChannel

    admin_users = (
        db.query(User)
        .filter(User.clinic_id == doctor.clinic_id, User.role == UserRole.ADMIN, User.is_active == True)
        .all()
    )

    doc_name = f"Dr. {doctor.first_name} {doctor.last_name}"
    affected_count = count_affected_appointments(db, doctor.id, doctor.clinic_id, start_dt, end_dt)
    event_key = f"doctor_time_off:{time_off.id}:created"

    for admin_user in admin_users:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=doctor.clinic_id,
            user_id=admin_user.id,
            title=f"{doc_name} Yeni İzin Talebi Oluşturdu",
            body=f"{start_dt.strftime('%d.%m.%Y %H:%M')} - {end_dt.strftime('%d.%m.%Y %H:%M')} | Etkilenen Randevu: {affected_count} | Sebep: {reason or 'Belirtilmedi'}",
            event_key=event_key,
            channel=NotificationChannel.IN_APP.value,
            recipient=admin_user.email,
        )

    db.commit()
    db.refresh(time_off)
    return time_off


def count_affected_appointments(db: Session, doctor_id: int, clinic_id: int, start_dt: datetime, end_dt: datetime) -> int:
    """
    Belirtilen izin zaman aralığıyla çakışan aktif randevuların sayısını hesaplar.
    """
    return (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.clinic_id == clinic_id,
            Appointment.status != AppointmentStatus.CANCELLED,
            Appointment.start_datetime < end_dt,
            Appointment.end_datetime > start_dt,
        )
        .scalar()
        or 0
    )


def format_time_off_response(db: Session, to: DoctorTimeOff) -> TimeOffRequestResponse:
    """
    DoctorTimeOff modelini şemaya dönüştürür ve çakışan randevu sayısını ekler.
    """
    doc_name = f"Dr. {to.doctor.first_name} {to.doctor.last_name}" if to.doctor else None
    affected_count = count_affected_appointments(
        db=db,
        doctor_id=to.doctor_id,
        clinic_id=to.clinic_id,
        start_dt=to.start_datetime,
        end_dt=to.end_datetime,
    )
    return TimeOffRequestResponse(
        id=to.id,
        clinic_id=to.clinic_id,
        doctor_id=to.doctor_id,
        doctor_name=doc_name,
        start_datetime=to.start_datetime,
        end_datetime=to.end_datetime,
        reason=to.reason,
        status=to.status,
        affected_appointments_count=affected_count,
        reviewed_by_user_id=to.reviewed_by_user_id,
        reviewed_at=to.reviewed_at,
        rejection_reason=to.rejection_reason,
        created_at=to.created_at,
        updated_at=to.updated_at,
    )


def get_doctor_time_off_requests(
    db: Session,
    doctor: Doctor,
    status_val: Optional[TimeOffStatus] = None,
) -> List[TimeOffRequestResponse]:
    """
    Doktorun kendi izin taleplerini getirir.
    """
    query = db.query(DoctorTimeOff).filter(
        DoctorTimeOff.doctor_id == doctor.id,
        DoctorTimeOff.clinic_id == doctor.clinic_id,
    )
    if status_val:
        query = query.filter(DoctorTimeOff.status == status_val)

    time_offs = query.order_by(DoctorTimeOff.start_datetime.desc()).all()
    return [format_time_off_response(db, to) for to in time_offs]


def cancel_doctor_time_off_request(db: Session, doctor: Doctor, request_id: int, actor_user_id: int = None) -> DoctorTimeOff:
    """
    Doktorun PENDING durumundaki kendi izin talebini iptal eder.
    """
    to = (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.id == request_id,
            DoctorTimeOff.doctor_id == doctor.id,
            DoctorTimeOff.clinic_id == doctor.clinic_id,
        )
        .first()
    )
    if not to:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İzin talebi bulunamadı.",
        )

    if to.status != TimeOffStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sadece bekleyen (PENDING) durumundaki izin talepleri iptal edilebilir.",
        )

    actor_user = db.query(User).filter(User.id == actor_user_id).first() if actor_user_id else None
    to.status = TimeOffStatus.CANCELLED
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="TIME_OFF_CANCELLED_BY_DOCTOR",
        entity_type="DOCTOR_TIME_OFF",
        entity_id=to.id,
        new_values={"status": TimeOffStatus.CANCELLED.value},
    )
    db.commit()
    db.refresh(to)
    return to


def list_admin_time_off_requests(
    db: Session,
    clinic_id: int,
    status_val: Optional[TimeOffStatus] = None,
) -> List[TimeOffRequestResponse]:
    """
    Admin için klinikteki tüm doktor izin taleplerini getirir.
    """
    query = db.query(DoctorTimeOff).filter(DoctorTimeOff.clinic_id == clinic_id)
    if status_val:
        query = query.filter(DoctorTimeOff.status == status_val)

    time_offs = query.order_by(DoctorTimeOff.created_at.desc()).all()
    return [format_time_off_response(db, to) for to in time_offs]


def list_admin_time_off_requests_for_doctor(
    db: Session,
    clinic_id: int,
    doctor_id: int,
    status_val: Optional[TimeOffStatus] = None,
) -> List[TimeOffRequestResponse]:
    """
    Admin için belirli bir doktorun izin taleplerini getirir.
    """
    query = db.query(DoctorTimeOff).filter(
        DoctorTimeOff.clinic_id == clinic_id,
        DoctorTimeOff.doctor_id == doctor_id,
    )
    if status_val:
        query = query.filter(DoctorTimeOff.status == status_val)

    time_offs = query.order_by(DoctorTimeOff.created_at.desc()).all()
    return [format_time_off_response(db, to) for to in time_offs]


def review_admin_time_off_request(
    db: Session,
    clinic_id: int,
    request_id: int,
    reviewer_user: User,
    new_status: TimeOffStatus,
    rejection_reason: Optional[str] = None,
) -> TimeOffRequestResponse:
    """
    Admin / Yetkili Personel tarafından doktor izin talebinin onaylanması veya reddedilmesi.
    Doktor kendi talebini onaylayamaz!
    """
    to = db.query(DoctorTimeOff).filter(DoctorTimeOff.id == request_id, DoctorTimeOff.clinic_id == clinic_id).first()
    if not to:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İzin talebi bulunamadı.",
        )

    # Doktor kendi iznini onaylayamaz
    if to.doctor and to.doctor.user_id == reviewer_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doktorlar kendi izin taleplerini onaylayamaz veya reddedemez.",
        )

    if new_status not in (TimeOffStatus.APPROVED, TimeOffStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz durum. Onay için APPROVED veya REJECTED seçilmelidir.",
        )

    to.status = new_status
    to.reviewed_by_user_id = reviewer_user.id
    to.reviewed_at = datetime.now(timezone.utc)
    if new_status == TimeOffStatus.REJECTED and rejection_reason:
        to.rejection_reason = rejection_reason

    db.flush()

    audit_action = "TIME_OFF_APPROVED" if new_status == TimeOffStatus.APPROVED else "TIME_OFF_REJECTED"
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=reviewer_user,
        action=audit_action,
        entity_type="DOCTOR_TIME_OFF",
        entity_id=to.id,
        new_values={
            "status": new_status.value,
            "rejection_reason": rejection_reason,
        },
    )

    # Doktora uygulama içi bildirim gönder
    if to.doctor and to.doctor.user_id:
        from app.models.notification import NotificationChannel
        status_tr = "onaylandı" if new_status == TimeOffStatus.APPROVED else "reddedildi"
        event_key = f"doctor_time_off:{to.id}:{new_status.value.lower()}"
        reason_str = f" Sebep: {rejection_reason}" if (new_status == TimeOffStatus.REJECTED and rejection_reason) else ""
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=clinic_id,
            user_id=to.doctor.user_id,
            title=f"İzin Talebiniz {status_tr.capitalize()}",
            body=f"{to.start_datetime.strftime('%d.%m.%Y')} tarihli izin talebiniz {status_tr}.{reason_str}",
            event_key=event_key,
            channel=NotificationChannel.IN_APP.value,
            recipient=reviewer_user.email,
        )

    db.commit()
    db.refresh(to)
    return format_time_off_response(db, to)



def get_doctor_schedule(
    db: Session,
    doctor: Doctor,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> DoctorScheduleResponse:
    """
    Doktorun çalışma planını, randevularını ve onaylı izinlerini döner.
    """
    raw_working_periods = (
        db.query(DoctorSchedule)
        .filter(DoctorSchedule.doctor_id == doctor.id, DoctorSchedule.clinic_id == doctor.clinic_id)
        .all()
    )
    working_periods = [
        {
            "id": w.id,
            "day_of_week": w.day_of_week,
            "start_time": w.start_time.strftime("%H:%M") if hasattr(w.start_time, "strftime") else str(w.start_time),
            "end_time": w.end_time.strftime("%H:%M") if hasattr(w.end_time, "strftime") else str(w.end_time),
            "is_active": w.is_active,
        }
        for w in raw_working_periods
    ]

    appts = get_doctor_appointments(db, doctor, date_from=date_from, date_to=date_to)

    to_query = db.query(DoctorTimeOff).filter(
        DoctorTimeOff.doctor_id == doctor.id,
        DoctorTimeOff.clinic_id == doctor.clinic_id,
        DoctorTimeOff.status == TimeOffStatus.APPROVED,
    )
    if date_from:
        baslangic = datetime.combine(date_from, time.min).replace(tzinfo=timezone.utc)
        to_query = to_query.filter(DoctorTimeOff.end_datetime >= baslangic)
    if date_to:
        bitis = datetime.combine(date_to, time.max).replace(tzinfo=timezone.utc)
        to_query = to_query.filter(DoctorTimeOff.start_datetime <= bitis)

    approved_tos = [format_time_off_response(db, to) for to in to_query.all()]

    return DoctorScheduleResponse(
        working_periods=working_periods,
        appointments=[RandevuCevabi.model_validate(a) for a in appts],
        approved_time_off=approved_tos,
        approved_time_offs=approved_tos,
    )


def get_patient_quick_view(db: Session, doctor: Doctor, patient_id: int) -> PatientQuickViewResponse:
    """
    Doktorun yetkili olduğu hasta özet bilgilerini getirir.
    Doktor sadece kendi kliniğindeki ve randevusu olan / klinikteki hastaya erişebilir.
    """
    patient = (
        db.query(Patient)
        .filter(Patient.id == patient_id, Patient.clinic_id == doctor.clinic_id)
        .first()
    )
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı.",
        )

    # Doktorun bu hastayla ilişkisi doğrulanır
    has_app = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.patient_id == patient.id,
            Appointment.clinic_id == doctor.clinic_id,
        )
        .first()
    )
    if not has_app:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu hastaya atanmış aktif veya geçmiş randevunuz bulunmamaktadır.",
        )

    # Hastanın randevuları
    recent_apps = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id, Appointment.clinic_id == doctor.clinic_id)
        .order_by(Appointment.start_datetime.desc())
        .limit(5)
        .all()
    )

    from app.services import clinical_service
    history = clinical_service.get_clinical_history(db, doctor.clinic_id, patient.id)

    return PatientQuickViewResponse(
        patient_id=patient.id,
        first_name=patient.first_name,
        last_name=patient.last_name,
        phone=patient.phone,
        email=patient.email,
        recent_appointments=[RandevuCevabi.model_validate(a) for a in recent_apps],
        clinical_notes=history.clinical_notes,
        treatment_plans=history.treatment_plans,
        procedures=history.clinical_procedures,
    )


def get_doctor_profile(db: Session, doctor: Doctor, user: User) -> DoctorProfileResponse:
    """
    Doktor profil bilgilerini döner.
    """
    return DoctorProfileResponse(
        id=doctor.id,
        user_id=doctor.user_id,
        clinic_id=doctor.clinic_id,
        first_name=doctor.first_name,
        last_name=doctor.last_name,
        specialty=doctor.specialty,
        bio=doctor.bio,
        image_url=doctor.image_url,
        email=user.email,
        phone=None,
    )


def update_doctor_profile(
    db: Session,
    doctor: Doctor,
    user: User,
    bio: Optional[str] = None,
    image_url: Optional[str] = None,
) -> DoctorProfileResponse:
    """
    Doktor profilini günceller (Sadece güvenli kişisel alanlar: bio, image_url).
    """
    if bio is not None:
        doctor.bio = bio
    if image_url is not None:
        doctor.image_url = image_url

    db.flush()
    db.commit()
    db.refresh(doctor)
    return get_doctor_profile(db, doctor, user)
