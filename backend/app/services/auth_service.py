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


def kullanici_email_ile_getir(
    db: Session, email: str, klinik_id: Optional[int] = None
) -> Optional[User]:
    """
    Verilen e-posta adresine sahip kullanıcıyı getirir.
    Eğer klinik_id verilmişse o klinik özelinde sorgular.
    """
    query = db.query(User).filter(User.email == email)
    if klinik_id is not None:
        query = query.filter((User.clinic_id == klinik_id) | (User.clinic_id.is_(None)))
    return query.first()


def kullanici_kaydet(db: Session, kayit_veri: KullaniciKayitIstegi) -> User:
    """
    Yeni bir kullanıcı (PATIENT, STAFF veya ADMIN) hesabı ve ilgili profilini kaydeder.
    
    Güvenlik Kuralları:
    1. İstemciden gelen dahili numeric `clinic_id` kesinlikle kabul edilmez.
    2. ADMIN kaydı için geçerli `clinic_code` ve doğru `admin_registration_id` zorunludur.
    3. STAFF kaydı için geçerli `clinic_code` ve doğru `staff_registration_id` zorunludur.
    4. PATIENT kaydı için `clinic_code` verilmişse o klinik doğrulanır; verilmemişse varsayılan aktif klinik atanır.
    """
    # 1. Rol Bazlı Güvenlik Kontrolleri & Klinik Çözümleme
    klinik: Optional[Clinic] = None

    if kayit_veri.role == UserRole.ADMIN:
        if not kayit_veri.clinic_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Yönetici kaydı için Klinik Kodu zorunludur.",
            )
        
        # ADMIN gizli kod doğrulama
        admin_secret = settings.ADMIN_REGISTRATION_ID
        if not admin_secret or not kayit_veri.admin_registration_id or not secrets.compare_digest(
            kayit_veri.admin_registration_id, admin_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Yönetici kaydı doğrulanamadı.",
            )
        
        klinik = resolve_clinic_by_registration_code(db, kayit_veri.clinic_code)
        if not klinik:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geçersiz klinik kayıt kodu.",
            )

    elif kayit_veri.role == UserRole.STAFF:
        if not kayit_veri.clinic_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Personel kaydı için Klinik Kodu zorunludur.",
            )
        
        # STAFF gizli kod doğrulama
        staff_secret = settings.STAFF_REGISTRATION_ID
        if not staff_secret or not kayit_veri.staff_registration_id or not secrets.compare_digest(
            kayit_veri.staff_registration_id, staff_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Personel kaydı doğrulanamadı.",
            )
        
        klinik = resolve_clinic_by_registration_code(db, kayit_veri.clinic_code)
        if not klinik:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geçersiz klinik kayıt kodu.",
            )

    else:
        # UserRole.PATIENT
        if kayit_veri.clinic_code:
            klinik = resolve_clinic_by_registration_code(db, kayit_veri.clinic_code)
            if not klinik:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Geçersiz klinik kayıt kodu.",
                )
        else:
            # Varsayılan ilk aktif klinikle ilişkilendir
            klinik = db.query(Clinic).filter(Clinic.is_active == True).first()
            if not klinik:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Sistemde aktif klinik bulunamadı.",
                )

    # 2. Aynı e-posta adresiyle aynı klinikte kayıtlı kullanıcı var mı kontrol et
    mevcut_kullanici = kullanici_email_ile_getir(db, email=kayit_veri.email, klinik_id=klinik.id)
    if mevcut_kullanici:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile zaten kayıtlı bir hesap bulunmaktadır.",
        )

    # 3. Şifreyi hashle ve User kaydını oluştur
    yeni_kullanici = User(
        clinic_id=klinik.id,
        email=kayit_veri.email,
        password_hash=sifre_hashle(kayit_veri.password),
        role=kayit_veri.role,
        is_active=True,
    )
    db.add(yeni_kullanici)
    db.flush()

    # 4. PATIENT için Patient profilini oluştur
    if kayit_veri.role == UserRole.PATIENT:
        yeni_hasta = Patient(
            clinic_id=klinik.id,
            user_id=yeni_kullanici.id,
            first_name=kayit_veri.first_name,
            last_name=kayit_veri.last_name,
            phone=kayit_veri.phone or "",
            email=kayit_veri.email,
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
    Eğer doğrulama başarılı ise User nesnesini döndürür, aksi takdirde None döndürür.
    """
    kullanici = kullanici_email_ile_getir(db, email=email, klinik_id=klinik_id)
    if not kullanici:
        return None
    if not sifre_dogrula(sifre, kullanici.password_hash):
        return None
    if not kullanici.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kullanıcı hesabı pasif durumdadır.",
        )
    return kullanici
