"""
FastAPI Bağımlılık Enjeksiyonları (Dependencies) ve Güvenlik Denetimleri.

Bu modül JWT token doğrulama, kullanıcı yetkilendirme (PATIENT, STAFF, ADMIN)
ve tenant/hasta izolasyonu denetimlerini yürütür.
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.db.session import veritabani_oturumu_al
from app.core.security import token_cozumle
from app.models.user import User, UserRole
from app.models.patient import Patient

# OAuth2 şeması - /api/v1/auth/login uç noktasından token alır
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def mevcut_kullaniciyi_getir(
    db: Session = Depends(veritabani_oturumu_al),
    token: str = Depends(oauth2_scheme),
) -> User:
    """
    Gelen JWT bearer token'ı doğrular ve aktif veritabanı kullanıcısını getirir.
    Token geçersiz ise 401 Unauthorized istisnası fırlatır.
    """
    kimlik_dogrulama_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulanamadı. Geçersiz veya süresi dolmuş token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = token_cozumle(token)
        user_id_str: Optional[str] = payload.get("sub")
        if user_id_str is None:
            raise kimlik_dogrulama_hatasi
        user_id = int(user_id_str)
    except Exception:
        raise kimlik_dogrulama_hatasi

    kullanici = db.query(User).filter(User.id == user_id).first()
    if not kullanici:
        raise kimlik_dogrulama_hatasi

    if not kullanici.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kullanıcı hesabı pasif durumdadır.",
        )
    return kullanici


def mevcut_hasta_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının PATIENT rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Hasta yetkisi gereklidir).",
        )
    return mevcut_kullanici


def mevcut_doktor_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Geçerli kullanıcının DOCTOR rolüne sahip olduğunu ve ilintili doktor profilinin olduğunu doğrular.
    """
    from app.models.doctor import Doctor
    if mevcut_kullanici.role != UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Doktor yetkisi gereklidir).",
        )
    doktor = (
        db.query(Doctor)
        .filter(
            Doctor.user_id == mevcut_kullanici.id,
            Doctor.clinic_id == mevcut_kullanici.clinic_id,
        )
        .first()
    )
    if not doktor:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Kullanıcı hesabına bağlı aktif doktor profili bulunamadı.",
        )
    return doktor



def mevcut_personel_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının STAFF veya ADMIN rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role not in (UserRole.STAFF, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Personel veya Admin yetkisi gereklidir).",
        )
    return mevcut_kullanici


def mevcut_admin_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının ADMIN rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Sadece Klinik Yönetici/Admin).",
        )
    return mevcut_kullanici


def klinik_erisimini_dogrula(
    hedef_klinik_id: int,
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> None:
    """
    Tenant İzolasyonu Denetimi:
    Kullanıcının erişmeye çalıştığı hedef_klinik_id ile kendi klinik_id değerinin eşleştiğini doğrular.
    Eşleşmeme durumunda 403 Forbidden istisnası fırlatır (Klinik A, Klinik B verisine erişemez).
    """
    # Kullanıcı bir kliniğe bağlıysa ve hedef klinik farklıysa erişim engellenir
    if mevcut_kullanici.clinic_id is not None and mevcut_kullanici.clinic_id != hedef_klinik_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait verilere erişim yetkiniz yoktur.",
        )


def hasta_erisimini_dogrula(
    hedef_hasta_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Patient:
    """
    Hasta İzolasyonu Denetimi:
    1. Hasta rolündeki kullanıcı sadece kendi hasta profiline erişebilir.
    2. Personel veya Admin rollerindeki kullanıcılar kendi kliniklerine bağlı hastaların profiline erişebilir.
    """
    hasta = db.query(Patient).filter(Patient.id == hedef_hasta_id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı.",
        )

    # Hasta rolündeki kullanıcı denetimi
    if mevcut_kullanici.role == UserRole.PATIENT:
        if hasta.user_id != mevcut_kullanici.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Başka bir hastanın özel verilerine erişim izniniz yoktur.",
            )

    # Personel/Admin rolündeki kullanıcı denetimi (Klinik İzolasyonu)
    elif mevcut_kullanici.clinic_id is not None:
        if hasta.clinic_id != mevcut_kullanici.clinic_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farklı bir kliniğin hastasına erişim yetkiniz yoktur.",
            )

    return hasta


# Alias Exports
get_db = veritabani_oturumu_al
require_admin = mevcut_admin_getir
require_staff_or_admin = mevcut_personel_getir
require_doctor = mevcut_doktor_getir
