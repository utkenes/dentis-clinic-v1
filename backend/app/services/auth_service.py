"""
Kimlik Doğrulama ve Kullanıcı Yönetimi İş Mantığı Servisi.

Bu modül hasta kaydı, kullanıcı doğrulama ve klinik ilişkilendirme
mantığını yönetir. Multi-tenant güvenlik kurallarına uygun hareket eder.
"""

from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.schemas.auth import HastaKayitIstegi
from app.core.security import sifre_hashle, sifre_dogrula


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


def hasta_kaydet(db: Session, kayit_veri: HastaKayitIstegi) -> User:
    """
    Yeni bir hasta kullanıcısı ve hasta profilini atomik bir işlemle kaydeder.
    E-posta adresi belirtilen klinikte zaten kayıtlı ise 400 Hatası fırlatır.
    """
    # 1. Hedef kliniği doğrula
    klinik = klinik_slug_veya_id_ile_getir(
        db, klinik_id=kayit_veri.clinic_id, klinik_slug=kayit_veri.clinic_slug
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
        role=UserRole.PATIENT,
        is_active=True,
    )
    db.add(yeni_kullanici)
    db.flush()  # yeni_kullanici.id elde etmek için flush edilir

    # 4. Patient profilini oluştur
    yeni_hasta = Patient(
        clinic_id=klinik.id,
        user_id=yeni_kullanici.id,
        first_name=kayit_veri.first_name,
        last_name=kayit_veri.last_name,
        phone=kayit_veri.phone,
        email=kayit_veri.email,
    )
    db.add(yeni_hasta)

    db.commit()
    db.refresh(yeni_kullanici)
    return yeni_kullanici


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
