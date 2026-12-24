"""
Klinik İş Mantığı Servisi: Doktor, Hizmet, Çalışma Saatleri ve İzin Yönetimi.

Bu modül multi-tenant izolasyonu altında doktorların, sunulan hizmetlerin,
doktor-hizmet eşleştirmelerinin, çalışma planlarının ve izinlerinin yönetimini yürütür.
"""

from typing import List, Optional
from datetime import time, datetime, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.doctor import Doctor, doctor_services
from app.models.service import Service
from app.models.schedule import DoctorSchedule, DoctorTimeOff
from app.models.patient import Patient
from app.models.clinic import Clinic
from app.models.appointment import Appointment, AppointmentStatus
from app.models.user import User

from app.schemas.doctor import DoktorOlusturIstegi, DoktorGuncelleIstegi
from app.schemas.service import HizmetOlusturIstegi, HizmetGuncelleIstegi
from app.schemas.clinic import ClinicUpdate
from app.services import audit_service
from app.schemas.schedule import (
    CalismaPlaniOlusturIstegi,
    IzinDonemiOlusturIstegi,
    IzinDonemiGuncelleIstegi,
)


from typing import List, Optional, Tuple


def validate_doctor_service_eligibility(
    db: Session,
    clinic_id: int,
    doctor_id: int,
    service_id: int,
) -> Tuple[Doctor, Service]:
    """
    Doktor ve Hizmet uyumluluğunu tek bir noktadan atomik olarak doğrular.
    1. Klinik aktif olmalıdır.
    2. Doktor bulunmalı, kliniğe ait olmalı ve aktif olmalıdır.
    3. Hizmet bulunmalı, kliniğe ait olmalı ve aktif olmalıdır.
    4. Doktor - Hizmet eşleşmesi (doctor_services) mevcut olmalıdır.
    """
    klinik = db.query(Clinic).filter(Clinic.id == clinic_id, Clinic.is_active == True).first()
    if not klinik:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klinik bulunamadı veya pasif durumda.",
        )

    doktor = db.query(Doctor).filter(Doctor.id == doctor_id, Doctor.clinic_id == clinic_id).first()
    if not doktor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doktor bulunamadı veya bu kliniğe ait değil.",
        )
    if not doktor.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen doktor pasif durumdadır.",
        )

    hizmet = db.query(Service).filter(Service.id == service_id, Service.clinic_id == clinic_id).first()
    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hizmet bulunamadı veya bu kliniğe ait değil.",
        )
    if not hizmet.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen hizmet pasif durumdadır.",
        )

    if hizmet not in doktor.services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen doktor bu hizmeti vermemektedir.",
        )

    return doktor, hizmet


# ==========================================
# 1. DOKTOR YÖNETİMİ
# ==========================================


def doktorlari_getir(
    db: Session, klinik_id: int, sadece_aktif: bool = False
) -> List[Doctor]:
    """
    Belirtilen kliniğe ait doktorları listeler.
    sadece_aktif=True ise sadece aktif doktorlar döndürülür.
    """
    query = db.query(Doctor).filter(Doctor.clinic_id == klinik_id)
    if sadece_aktif:
        query = query.filter(Doctor.is_active == True)
    return query.order_by(Doctor.id.asc()).all()


def doktor_getir(
    db: Session, klinik_id: int, doktor_id: int, sadece_aktif: bool = False
) -> Doctor:
    """
    Belirtilen kliniğe ait tek bir doktoru getirir.
    Klinik uyuşmazlığı durumunda 404 hatası döndürülerek tenant izolasyonu sağlanır.
    """
    query = db.query(Doctor).filter(Doctor.id == doktor_id, Doctor.clinic_id == klinik_id)
    if sadece_aktif:
        query = query.filter(Doctor.is_active == True)
    doktor = query.first()

    if not doktor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doktor bulunamadı veya bu kliniğe ait değil.",
        )
    return doktor


def doktor_olustur(
    db: Session, klinik_id: int, doktor_veri: DoktorOlusturIstegi, actor_user: Optional[User] = None
) -> Doctor:
    """
    Yeni bir doktor ekler. Klinik_id doğrulanmış oturumdan alınır.
    create_login_account=True ise hem User(role=DOCTOR) hem de Doctor kaydı tek işlemde oluşturulur.
    İlişkili hizmetler atomik olarak doğrulanır ve eklenir.
    Varsayılan çalışma saatleri seçilmişse atomik olarak oluşturulur.
    """
    linked_user_id: Optional[int] = None

    if doktor_veri.create_login_account:
        if not doktor_veri.email or not doktor_veri.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Giriş hesabı oluşturmak için e-posta ve şifre zorunludur.",
            )
        
        # E-posta çakışması kontrolü
        mevcut_kullanici = db.query(User).filter(User.email == doktor_veri.email).first()
        if mevcut_kullanici:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bu e-posta adresi ile zaten kayıtlı bir kullanıcı hesabı bulunmaktadır.",
            )

        from app.core.security import sifre_hashle
        from app.models.user import UserRole

        yeni_kullanici = User(
            clinic_id=klinik_id,
            email=doktor_veri.email,
            password_hash=sifre_hashle(doktor_veri.password),
            role=UserRole.DOCTOR,
            is_active=True,
        )
        db.add(yeni_kullanici)
        db.flush()
        linked_user_id = yeni_kullanici.id

    yeni_doktor = Doctor(
        clinic_id=klinik_id,
        user_id=linked_user_id,
        first_name=doktor_veri.first_name,
        last_name=doktor_veri.last_name,
        specialty=doktor_veri.specialty,
        bio=doktor_veri.bio,
        image_url=doktor_veri.image_url,
        is_active=True,
    )

    # Hizmet İlişkilendirmeleri Doğrulaması (Cross-tenant koruması)
    if doktor_veri.service_ids:
        benzersiz_ids = list(set(doktor_veri.service_ids))
        hizmetler = (
            db.query(Service)
            .filter(Service.id.in_(benzersiz_ids), Service.clinic_id == klinik_id)
            .all()
        )
        if len(hizmetler) != len(benzersiz_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Seçilen hizmetlerden bazıları bulunamadı veya farklı bir kliniğe ait.",
            )
        yeni_doktor.services = hizmetler

    db.add(yeni_doktor)
    db.flush()

    # Varsayılan Çalışma Saatleri (Pazartesi-Cuma 09:00-17:00)
    if doktor_veri.create_default_schedule:
        for gun in range(5):
            sch = DoctorSchedule(
                clinic_id=klinik_id,
                doctor_id=yeni_doktor.id,
                day_of_week=gun,
                start_time=time(9, 0),
                end_time=time(17, 0),
                is_active=True,
            )
            db.add(sch)

    audit_service.log_audit(
        db=db,
        clinic_id=klinik_id,
        actor_user=actor_user,
        action="DOCTOR_CREATE",
        entity_type="doctor",
        entity_id=yeni_doktor.id,
        new_values={"first_name": yeni_doktor.first_name, "last_name": yeni_doktor.last_name, "specialty": yeni_doktor.specialty},
    )

    db.commit()
    db.refresh(yeni_doktor)
    return yeni_doktor


def doktor_guncelle(
    db: Session, klinik_id: int, doktor_id: int, guncelleme_veri: DoktorGuncelleIstegi, actor_user: Optional[User] = None
) -> Doctor:
    """
    Var olan bir doktorun bilgilerini günceller.
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)
    eski_veriler = {"first_name": doktor.first_name, "last_name": doktor.last_name, "specialty": doktor.specialty, "is_active": doktor.is_active}

    veriler = guncelleme_veri.model_dump(exclude_unset=True)

    if "service_ids" in veriler:
        service_ids = veriler.pop("service_ids")
        if service_ids is not None:
            benzersiz_ids = list(set(service_ids))
            if benzersiz_ids:
                hizmetler = (
                    db.query(Service)
                    .filter(Service.id.in_(benzersiz_ids), Service.clinic_id == klinik_id)
                    .all()
                )
                if len(hizmetler) != len(benzersiz_ids):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Seçilen hizmetlerden bazıları bulunamadı veya farklı bir kliniğe ait.",
                    )
                doktor.services = hizmetler
            else:
                doktor.services = []

    for anahtar, deger in veriler.items():
        setattr(doktor, anahtar, deger)

    audit_service.log_audit(
        db=db,
        clinic_id=klinik_id,
        actor_user=actor_user,
        action="DOCTOR_UPDATE",
        entity_type="doctor",
        entity_id=doktor.id,
        old_values=eski_veriler,
        new_values=guncelleme_veri.model_dump(exclude_unset=True),
    )

    db.commit()
    db.refresh(doktor)
    return doktor



def doktor_pasife_al(db: Session, klinik_id: int, doktor_id: int, actor_user: Optional[User] = None) -> Doctor:
    """
    Doktoru pasife alır (soft delete).
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)
    doktor.is_active = False

    audit_service.log_audit(
        db=db,
        clinic_id=klinik_id,
        actor_user=actor_user,
        action="DOCTOR_DEACTIVATE",
        entity_type="doctor",
        entity_id=doktor.id,
        old_values={"is_active": True},
        new_values={"is_active": False},
    )

    db.commit()
    db.refresh(doktor)
    return doktor


# ==========================================
# 2. HİZMET (SERVİS) YÖNETİMİ
# ==========================================

def hizmetleri_getir(
    db: Session, klinik_id: int, sadece_aktif: bool = False
) -> List[Service]:
    """
    Kliniğe ait hizmetleri listeler.
    """
    query = db.query(Service).filter(Service.clinic_id == klinik_id)
    if sadece_aktif:
        query = query.filter(Service.is_active == True)
    return query.order_by(Service.id.asc()).all()


def hizmet_getir(
    db: Session, klinik_id: int, hizmet_id: int, sadece_aktif: bool = False
) -> Service:
    """
    Tek bir hizmeti getirir.
    """
    query = db.query(Service).filter(Service.id == hizmet_id, Service.clinic_id == klinik_id)
    if sadece_aktif:
        query = query.filter(Service.is_active == True)
    hizmet = query.first()

    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hizmet bulunamadı veya bu kliniğe ait değil.",
        )
    return hizmet


def hizmet_olustur(
    db: Session, klinik_id: int, hizmet_veri: HizmetOlusturIstegi
) -> Service:
    """
    Yeni bir hizmet oluşturur. Hizmet süresi pozitif olmalıdır.
    """
    if hizmet_veri.duration_minutes <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hizmet süresi 0'dan büyük olmalıdır.",
        )

    yeni_hizmet = Service(
        clinic_id=klinik_id,
        name=hizmet_veri.name,
        description=hizmet_veri.description,
        duration_minutes=hizmet_veri.duration_minutes,
        is_active=True,
    )
    db.add(yeni_hizmet)
    db.commit()
    db.refresh(yeni_hizmet)
    return yeni_hizmet


def hizmet_guncelle(
    db: Session, klinik_id: int, hizmet_id: int, guncelleme_veri: HizmetGuncelleIstegi
) -> Service:
    """
    Hizmeti günceller.
    """
    hizmet = hizmet_getir(db, klinik_id=klinik_id, hizmet_id=hizmet_id)
    veriler = guncelleme_veri.model_dump(exclude_unset=True)

    if "duration_minutes" in veriler and veriler["duration_minutes"] <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hizmet süresi 0'dan büyük olmalıdır.",
        )

    for anahtar, deger in veriler.items():
        setattr(hizmet, anahtar, deger)

    db.commit()
    db.refresh(hizmet)
    return hizmet


def hizmet_pasife_al(db: Session, klinik_id: int, hizmet_id: int) -> Service:
    """
    Hizmeti pasife alır (soft delete).
    """
    hizmet = hizmet_getir(db, klinik_id=klinik_id, hizmet_id=hizmet_id)
    hizmet.is_active = False
    db.commit()
    db.refresh(hizmet)
    return hizmet


# ==========================================
# 3. DOKTOR - HİZMET EŞLEŞTİRMESİ
# ==========================================

def doktor_hizmetlerini_getir(
    db: Session, klinik_id: int, doktor_id: int, sadece_aktif: bool = False
) -> List[Service]:
    """
    Doktorun sunduğu hizmetlerin listesini getirir.
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)
    if sadece_aktif:
        return [s for s in doktor.services if s.is_active]
    return doktor.services



def doktor_hizmetlerini_guncelle(
    db: Session, klinik_id: int, doktor_id: int, hizmet_idleri: List[int]
) -> Doctor:
    """
    Doktorun sunduğu hizmetleri günceller.
    Çapraz tenant denetimi: Tüm hizmetlerin aynı kliniğe ait olduğu doğrulanır.
    Tekrarlayan kayıtlar engellenir.
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)

    # Benzersiz hizmet ID'leri alınır
    benzersiz_hizmet_idleri = list(set(hizmet_idleri))

    if benzersiz_hizmet_idleri:
        # İstenen hizmetleri veritabanından çek ve tümünün aynı kliniğe ait olduğunu doğrula
        hizmetler = (
            db.query(Service)
            .filter(Service.id.in_(benzersiz_hizmet_idleri), Service.clinic_id == klinik_id)
            .all()
        )
        if len(hizmetler) != len(benzersiz_hizmet_idleri):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Seçilen hizmetlerden bazıları bulunamadı veya farklı bir kliniğe ait.",
            )
        doktor.services = hizmetler
    else:
        doktor.services = []

    db.commit()
    db.refresh(doktor)
    return doktor


# ==========================================
# 4. DOKTOR ÇALIŞMA SAATLERİ (SCHEDULE) YÖNETİMİ
# ==========================================

def calisma_planlarini_getir(
    db: Session, klinik_id: int, doktor_id: int
) -> List[DoctorSchedule]:
    """
    Doktorun haftalık çalışma planlarını listeler.
    """
    doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)
    return (
        db.query(DoctorSchedule)
        .filter(
            DoctorSchedule.doctor_id == doktor_id,
            DoctorSchedule.clinic_id == klinik_id,
            DoctorSchedule.is_active == True,
        )
        .order_by(DoctorSchedule.day_of_week.asc(), DoctorSchedule.start_time.asc())
        .all()
    )


def calisma_plani_olustur(
    db: Session, klinik_id: int, doktor_id: int, plan_veri: CalismaPlaniOlusturIstegi
) -> DoctorSchedule:
    """
    Doktor için çalışma saati bloğu ekler.
    
    Kurallar:
    1. start_time < end_time olmalıdır.
    2. Aynı gün için çakışan (overlapping) çalışma saatleri eklenemez.
    3. Çakışmayan birden fazla blok eklenebilir (örn: 09:00-12:00 ve 13:00-17:00).
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)

    if plan_veri.start_time >= plan_veri.end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Başlangıç saati bitiş saatinden önce olmalıdır.",
        )

    # Aynı güne ait mevcut aktif planları çek
    mevcut_planlar = (
        db.query(DoctorSchedule)
        .filter(
            DoctorSchedule.doctor_id == doktor_id,
            DoctorSchedule.clinic_id == klinik_id,
            DoctorSchedule.day_of_week == plan_veri.day_of_week,
            DoctorSchedule.is_active == True,
        )
        .all()
    )

    # Çakışma kontrolü: (MevcutBaşlangıç < YeniBitiş) ve (MevcutBitiş > YeniBaşlangıç)
    for plan in mevcut_planlar:
        if plan.start_time < plan_veri.end_time and plan.end_time > plan_veri.start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Belirtilen çalışma saatleri mevcut planla çakışmaktadır ({plan.start_time.strftime('%H:%M')} - {plan.end_time.strftime('%H:%M')}).",
            )

    yeni_plan = DoctorSchedule(
        clinic_id=klinik_id,
        doctor_id=doktor.id,
        day_of_week=plan_veri.day_of_week,
        start_time=plan_veri.start_time,
        end_time=plan_veri.end_time,
        is_active=True,
    )
    db.add(yeni_plan)
    db.commit()
    db.refresh(yeni_plan)
    return yeni_plan


def calisma_plani_sil(db: Session, klinik_id: int, schedule_id: int) -> None:
    """
    Çalışma saati bloğunu siler.
    """
    plan = (
        db.query(DoctorSchedule)
        .filter(DoctorSchedule.id == schedule_id, DoctorSchedule.clinic_id == klinik_id)
        .first()
    )
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Çalışma planı bulunamadı veya bu kliniğe ait değil.",
        )
    db.delete(plan)
    db.commit()


# ==========================================
# 5. DOKTOR İZİN DÖNEMLERİ (TIME OFF) YÖNETİMİ
# ==========================================

def izin_donemlerini_getir(
    db: Session, klinik_id: int, doktor_id: int
) -> List[DoctorTimeOff]:
    """
    Doktorun izin dönemlerini listeler.
    """
    doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)
    return (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.doctor_id == doktor_id,
            DoctorTimeOff.clinic_id == klinik_id,
        )
        .order_by(DoctorTimeOff.start_datetime.asc())
        .all()
    )


def izin_donemi_olustur(
    db: Session, klinik_id: int, doktor_id: int, izin_veri: IzinDonemiOlusturIstegi
) -> DoctorTimeOff:
    """
    Doktor için izin dönemi kaydı oluşturur.
    Kural: start_datetime < end_datetime olmalıdır.
    """
    doktor = doktor_getir(db, klinik_id=klinik_id, doktor_id=doktor_id)

    if izin_veri.start_datetime >= izin_veri.end_datetime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="İzin başlangıç tarihi bitiş tarihinden önce olmalıdır.",
        )

    from app.models.schedule import TimeOffStatus

    yeni_izin = DoctorTimeOff(
        clinic_id=klinik_id,
        doctor_id=doktor.id,
        start_datetime=izin_veri.start_datetime,
        end_datetime=izin_veri.end_datetime,
        reason=izin_veri.reason,
        status=TimeOffStatus.APPROVED,
    )
    db.add(yeni_izin)
    db.commit()
    db.refresh(yeni_izin)
    return yeni_izin


def izin_donemi_guncelle(
    db: Session, klinik_id: int, time_off_id: int, guncelleme_veri: IzinDonemiGuncelleIstegi
) -> DoctorTimeOff:
    """
    İzin dönemini günceller.
    """
    izin = (
        db.query(DoctorTimeOff)
        .filter(DoctorTimeOff.id == time_off_id, DoctorTimeOff.clinic_id == klinik_id)
        .first()
    )
    if not izin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İzin dönemi bulunamadı veya bu kliniğe ait değil.",
        )

    veriler = guncelleme_veri.model_dump(exclude_unset=True)
    yeni_baslangic = veriler.get("start_datetime", izin.start_datetime)
    yeni_bitis = veriler.get("end_datetime", izin.end_datetime)

    if yeni_baslangic >= yeni_bitis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="İzin başlangıç tarihi bitiş tarihinden önce olmalıdır.",
        )

    for anahtar, deger in veriler.items():
        setattr(izin, anahtar, deger)

    db.commit()
    db.refresh(izin)
    return izin


def izin_donemi_sil(db: Session, klinik_id: int, time_off_id: int) -> None:
    """
    İzin dönemini siler.
    """
    izin = (
        db.query(DoctorTimeOff)
        .filter(DoctorTimeOff.id == time_off_id, DoctorTimeOff.clinic_id == klinik_id)
        .first()
    )
    if not izin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İzin dönemi bulunamadı veya bu kliniğe ait değil.",
        )
    db.delete(izin)
    db.commit()


# ==========================================
# 5. HASTA VE KLİNİK PROFİLİ YÖNETİMİ
# ==========================================

def klinik_hastalarini_getir(db: Session, klinik_id: int) -> List[Patient]:
    """
    Kliniğe ait hastaları randevu sayıları ile birlikte listeler.
    Multi-tenant izolasyonu: Sadece belirtilen klinik_id'ye ait hastalar döner.
    """
from sqlalchemy import or_

def klinik_hastalarini_getir(
    db: Session, klinik_id: int, search: Optional[str] = None, skip: int = 0, limit: int = 50
) -> List[dict]:
    """
    Kliniğe ait hastaları listeler ve sunucu taraflı arama filtresini (search) uygular.
    Arama first_name, last_name, ad-soyad birleşimi, telefon ve e-posta üzerinde normalize edilerek yapılır.
    """
    query = db.query(Patient).filter(Patient.clinic_id == klinik_id, Patient.is_archived == False)

    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Patient.first_name).like(term),
                func.lower(Patient.last_name).like(term),
                func.lower(Patient.first_name + " " + Patient.last_name).like(term),
                func.lower(Patient.phone).like(term),
                func.lower(Patient.email).like(term),
            )
        )

    hastalar = query.order_by(Patient.id.desc()).offset(skip).limit(limit).all()

    result = []
    for hasta in hastalar:
        sayi = (
            db.query(func.count(Appointment.id))
            .filter(Appointment.patient_id == hasta.id, Appointment.clinic_id == klinik_id)
            .scalar()
            or 0
        )
        last_app = (
            db.query(Appointment.start_datetime)
            .filter(
                Appointment.patient_id == hasta.id,
                Appointment.clinic_id == klinik_id,
                Appointment.status == AppointmentStatus.COMPLETED,
            )
            .order_by(Appointment.start_datetime.desc())
            .first()
        )
        next_app = (
            db.query(Appointment.start_datetime)
            .filter(
                Appointment.patient_id == hasta.id,
                Appointment.clinic_id == klinik_id,
                Appointment.start_datetime >= datetime.now(timezone.utc),
                Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]),
            )
            .order_by(Appointment.start_datetime.asc())
            .first()
        )

        result.append({
            "id": hasta.id,
            "clinic_id": hasta.clinic_id,
            "user_id": hasta.user_id,
            "first_name": hasta.first_name,
            "last_name": hasta.last_name,
            "full_name": f"{hasta.first_name} {hasta.last_name}",
            "phone": hasta.phone,
            "email": hasta.email,
            "patient_number": f"P-{hasta.id:04d}",
            "appointment_count": sayi,
            "last_visit": last_app[0] if last_app else None,
            "next_appointment": next_app[0] if next_app else None,
            "created_at": hasta.created_at,
            "is_archived": hasta.is_archived,
        })
    return result



def klinik_getir(db: Session, klinik_id: int) -> Clinic:
    """
    Klinik profil detayını getirir.
    """
    klinik = db.query(Clinic).filter(Clinic.id == klinik_id).first()
    if not klinik:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klinik bulunamadı.",
        )
    return klinik


def klinik_guncelle(db: Session, klinik_id: int, guncelleme_veri: ClinicUpdate, actor_user: Optional[User] = None) -> Clinic:
    """
    Klinik profil bilgilerini günceller (Sadece Admin yetkisi ile).
    """
    klinik = db.query(Clinic).filter(Clinic.id == klinik_id).first()
    if not klinik:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klinik bulunamadı.",
        )

    eski_veriler = {
        "name": klinik.name,
        "phone": klinik.phone,
        "email": klinik.email,
        "address": klinik.address,
        "logo_url": klinik.logo_url,
        "primary_color": klinik.primary_color,
    }

    veriler = guncelleme_veri.model_dump(exclude_unset=True)
    for anahtar, deger in veriler.items():
        if deger is not None:
            setattr(klinik, anahtar, deger)

    audit_service.log_audit(
        db=db,
        clinic_id=klinik_id,
        actor_user=actor_user,
        action="CLINIC_UPDATE",
        entity_type="clinic",
        entity_id=klinik.id,
        old_values=eski_veriler,
        new_values=veriler,
    )

    db.commit()
    db.refresh(klinik)
    return klinik
