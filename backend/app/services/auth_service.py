"""
Kimlik Doğrulama ve Kullanıcı Yönetimi İş Mantığı Servisi.

Bu modül kullanıcı kaydı, rol kontrolü, gizli kod doğrulamaları,
kullanıcı doğrulama ve klinik ilişkilendirme mantığını yönetir.
Multi-tenant güvenlik kurallarına uygun hareket eder.
"""

import secrets
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.schemas.auth import KullaniciKayitIstegi, HastaKayitIstegi
from app.core.security import sifre_hashle, sifre_dogrula
from app.core.config import settings


def resolve_clinic_by_registration_code(
    db: Session, clinic_code: Optional[str]
) -> Optional[Clinic]:
    """
    Klinik kayıt koduna (registration_code) göre aktif kliniği getirir.
    """
    if not clinic_code:
        return None
    return (
        db.query(Clinic)
        .filter(Clinic.registration_code == clinic_code, Clinic.is_active == True)
        .first()
    )


def klinik_slug_veya_id_ile_getir(
    db: Session, klinik_id: Optional[int] = None, klinik_slug: Optional[str] = None
) -> Clinic:
    """
    Belirtilen klinik_id veya klinik_slug değerine göre aktif kliniği getirir.
    Klinik bulunamazsa 404 HTTP istisnası fırlatır.
    """
    query = db.query(Clinic).filter(Clinic.is_active == True)
    if klinik_id is not None:
        klinik = query.filter(Clinic.id == klinik_id).first()
    elif klinik_slug is not None:
        klinik = query.filter(Clinic.slug == klinik_slug).first()
    else:
        # Varsayılan ilk aktif kliniği getirir
        klinik = query.first()

    if not klinik:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Belirtilen klinik bulunamadı veya pasif durumda.",
        )
    return klinik


from datetime import datetime, timezone, timedelta
from app.core.security import sifre_hashle, sifre_dogrula, validate_password_strength
from app.services import audit_service


def kullanici_email_ile_getir(
    db: Session, email: str, klinik_id: Optional[int] = None
) -> Optional[User]:
    """
    Verilen e-posta adresine sahip kullanıcıyı getirir.
    E-posta adresi her zaman normalize edilir (strip + lower).
    """
    clean_email = email.strip().lower()
    query = db.query(User).filter(User.email == clean_email)
    if klinik_id is not None:
        query = query.filter((User.clinic_id == klinik_id) | (User.clinic_id.is_(None)))
    return query.first()


def kullanici_kaydet(db: Session, kayit_veri: KullaniciKayitIstegi) -> User:
    """
    Halka açık yeni hasta kaydı oluşturur.
    
    Güvenlik Kuralları:
    1. Parola gücü merkezi olarak doğrulanır.
    2. E-posta normalize edilir.
    """
    validate_password_strength(kayit_veri.password)
    clean_email = kayit_veri.email.strip().lower()

    klinik: Optional[Clinic] = None

    if kayit_veri.clinic_code:
        klinik = resolve_clinic_by_registration_code(db, kayit_veri.clinic_code)
        if not klinik:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geçersiz klinik kayıt kodu.",
            )
    else:
        klinik = db.query(Clinic).filter(Clinic.is_active == True).first()
        if not klinik:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sistemde aktif klinik bulunamadı.",
            )

    # 2. Aynı e-posta adresiyle aynı klinikte kayıtlı kullanıcı var mı kontrol et
    mevcut_kullanici = kullanici_email_ile_getir(db, email=clean_email, klinik_id=klinik.id)
    if mevcut_kullanici:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile zaten kayıtlı bir hesap bulunmaktadır.",
        )

    # 3. Şifreyi hashle ve PATIENT rolünde User kaydını oluştur
    yeni_kullanici = User(
        clinic_id=klinik.id,
        email=clean_email,
        password_hash=sifre_hashle(kayit_veri.password),
        role=UserRole.PATIENT,
        is_active=True,
        auth_version=1,
    )
    db.add(yeni_kullanici)
    db.flush()

    # 4. Patient profilini oluştur
    yeni_hasta = Patient(
        clinic_id=klinik.id,
        user_id=yeni_kullanici.id,
        first_name=kayit_veri.first_name,
        last_name=kayit_veri.last_name,
        phone=kayit_veri.phone or "",
        email=clean_email,
    )
    db.add(yeni_hasta)

    db.commit()
    db.refresh(yeni_kullanici)
    return yeni_kullanici


def hasta_kaydet(db: Session, kayit_veri: HastaKayitIstegi) -> User:
    """
    Geriye dönük uyumluluk için hasta kaydı fonksiyonu wrapper'ı.
    """
    return kullanici_kaydet(db=db, kayit_veri=kayit_veri)


def kullanici_kimlik_dogrula(
    db: Session, email: str, sifre: str, klinik_id: Optional[int] = None
) -> Optional[User]:
    """
    Kullanıcının e-posta ve şifresini doğrular.
    
    Sertleştirilmiş Güvenlik Davranışı (Phase 18):
    1. E-posta adresi normalize edilir.
    2. Hesap kilitli ise (locked_until > now) 403 ACCOUNT_TEMPORARILY_LOCKED istisnası fırlatılır.
    3. Yanlış şifrede failed_login_count artırılır. Limit (AUTH_MAX_FAILED_ATTEMPTS) aşılırsa hesap kilitlenir.
    4. Kullanıcı varlığı dışarı sızdırılmaz (Generic 401 INVALID_CREDENTIALS).
    5. Başarılı girişte failed_login_count sıfırlanır ve LOGIN_SUCCESS loglanır.
    """
    clean_email = email.strip().lower() if email else ""
    kullanici = kullanici_email_ile_getir(db, email=clean_email, klinik_id=klinik_id)

    now_utc = datetime.now(timezone.utc)

    if kullanici:
        # Check Account Lockout safely handling naive/aware datetimes
        locked_until_aware = kullanici.locked_until.replace(tzinfo=timezone.utc) if (kullanici.locked_until and kullanici.locked_until.tzinfo is None) else kullanici.locked_until
        if locked_until_aware and locked_until_aware > now_utc:
            remaining_sec = int((locked_until_aware - now_utc).total_seconds())
            remaining_min = max(1, remaining_sec // 60)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"ACCOUNT_TEMPORARILY_LOCKED: Çok sayıda başarısız giriş denemesi nedeniyle hesabınız geçici olarak kilitlenmiştir. Lütfen {remaining_min} dakika sonra tekrar deneyiniz.",
            )


        if not kullanici.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Kullanıcı hesabı pasif durumdadır.",
            )

        # Validate Password
        if not sifre_dogrula(sifre, kullanici.password_hash):
            kullanici.failed_login_count += 1
            kullanici.last_failed_login_at = now_utc

            if kullanici.failed_login_count >= settings.AUTH_MAX_FAILED_ATTEMPTS:
                kullanici.locked_until = now_utc + timedelta(minutes=settings.AUTH_LOCKOUT_MINUTES)
                audit_service.log_audit(
                    db=db,
                    clinic_id=kullanici.clinic_id or 1,
                    actor_user=kullanici,
                    action="LOGIN_FAILURE_THRESHOLD_REACHED",
                    entity_type="user",
                    entity_id=kullanici.id,
                    new_values={
                        "failed_count": kullanici.failed_login_count,
                        "locked_until": kullanici.locked_until.isoformat(),
                    },
                )
            db.commit()
            return None

        # Successful Login
        kullanici.failed_login_count = 0
        kullanici.locked_until = None
        kullanici.last_successful_login_at = now_utc
        db.commit()

        audit_service.log_audit(
            db=db,
            clinic_id=kullanici.clinic_id or 1,
            actor_user=kullanici,
            action="LOGIN_SUCCESS",
            entity_type="user",
            entity_id=kullanici.id,
            new_values={"login_time": now_utc.isoformat()},
        )
        return kullanici

    # Dummy password verification to mitigate timing attacks if user does not exist
    sifre_dogrula("dummy_password_for_timing_mitigation", "$2b$12$eImiTXuWVxfM37uY4JANjO.bO5Z5vQ/1Gf5W7r7gK3r5N1bJ4Bq7u")
    return None

