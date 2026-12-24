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


from fastapi import Request

def mevcut_kullaniciyi_getir(
    request: Request,
    db: Session = Depends(veritabani_oturumu_al),
    token: str = Depends(oauth2_scheme),
) -> User:
    """
    Gelen JWT bearer token'ı doğrular, aktif veritabanı kullanıcısını getirir
    ve tenant lifecycle mutasyon erişimini denetler.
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

    # Deterministic Auth Version Revocation Check
    token_auth_version = payload.get("auth_version", 1)
    if kullanici.auth_version != token_auth_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="TOKEN_REVOKED: Oturumun geçerliliği sonlandırılmıştır. Lütfen tekrar giriş yapınız.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Central Tenant Lifecycle Mutation Enforcement
    if kullanici.clinic_id is not None:
        from app.models.clinic import Clinic
        from app.services.tenant_policy_service import check_tenant_mutation_access

        # Exclude billing reactivation/cancellation endpoints from SUSPENDED mutation block
        is_billing_endpoint = request.url.path.startswith("/api/v1/admin/subscription")
        if not is_billing_endpoint:
            clinic = db.query(Clinic).filter(Clinic.id == kullanici.clinic_id).first()
            if clinic:
                check_tenant_mutation_access(clinic, request_method=request.method)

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
    Geçerli kullanıcının STAFF, ADMIN, CLINIC_OWNER veya DOCTOR rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Personel veya Doktor yetkisi gereklidir).",
        )
    return mevcut_kullanici


def mevcut_personel_veya_doktor_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının STAFF, ADMIN, CLINIC_OWNER veya DOCTOR rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Klinik Personeli veya Doktor yetkisi gereklidir).",
        )
    return mevcut_kullanici



def mevcut_admin_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının ADMIN veya CLINIC_OWNER rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.CLINIC_OWNER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Sadece Klinik Yönetici/Admin).",
        )
    return mevcut_kullanici


def mevcut_owner_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının CLINIC_OWNER (veya varsayılan olarak ADMIN) rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role not in (UserRole.CLINIC_OWNER, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Sadece Klinik Sahibi/Owner).",
        )
    return mevcut_kullanici


def mevcut_platform_admin_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> User:
    """
    Geçerli kullanıcının PLATFORM_ADMIN rolüne sahip olduğunu doğrular.
    """
    if mevcut_kullanici.role != UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işleme erişim yetkiniz bulunmamaktadır (Sadece Platform Admin).",
        )
    return mevcut_kullanici


def klinik_erisimini_dogrula(
    hedef_klinik_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> None:
    """
    Tenant İzolasyonu Denetimi:
    Kullanıcının erişmeye çalıştığı hedef_klinik_id ile kendi klinik_id değerinin eşleştiğini doğrular.
    Eşleşmeme durumunda 403 Forbidden istisnası fırlatır (Klinik A, Klinik B verisine erişemez).
    """
    user_cid = get_user_clinic_id(mevcut_kullanici, db)
    if user_cid is not None and user_cid != hedef_klinik_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait verilere erişim yetkiniz yoktur.",
        )



def get_user_clinic_id(user: User, db: Optional[Session] = None) -> Optional[int]:
    """
    Kullanıcının bağlı olduğu klinik ID değerini getirir.
    Doktor kullanıcıları için varsayılan olarak Doctor profilindeki clinic_id değerine düşer.
    """
    if user.clinic_id is not None:
        return user.clinic_id
    if user.role == UserRole.DOCTOR and db is not None:
        from app.models.doctor import Doctor
        doc = db.query(Doctor).filter(Doctor.user_id == user.id).first()
        if doc and doc.clinic_id:
            return doc.clinic_id
    return None


def hasta_erisimini_dogrula(
    hedef_hasta_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Patient:
    """
    Hasta İzolasyonu Denetimi:
    1. PLATFORM_ADMIN rolündeki kullanıcılar hasta klinik verilerine erişemez.
    2. Hasta rolündeki kullanıcı sadece kendi hasta profiline erişebilir.
    3. Personel, Doktor veya Admin rollerindeki kullanıcılar kendi kliniklerine bağlı hastaların profiline erişebilir.
    """
    if mevcut_kullanici.role == UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PLATFORM_ADMIN rolündeki kullanıcılar hasta klinik verilerine erişemez.",
        )

    hasta = db.query(Patient).filter(Patient.id == hedef_hasta_id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı.",
        )

    if mevcut_kullanici.role == UserRole.PATIENT:
        if hasta.user_id != mevcut_kullanici.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Başka bir hastanın özel verilerine erişim izniniz yoktur.",
            )

    else:
        cid = get_user_clinic_id(mevcut_kullanici, db)
        if cid is not None and hasta.clinic_id != cid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farklı bir kliniğin hastasına erişim yetkiniz yoktur.",
            )

    return hasta




from fastapi import Request

def verifi_tenant_access(
    request: Request,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> None:
    """
    Central dependency inspecting tenant lifecycle status.
    Blocks mutations (POST, PUT, PATCH, DELETE) for SUSPENDED and CANCELLED tenants.
    """
    from app.models.clinic import Clinic
    from app.services.tenant_policy_service import check_tenant_mutation_access

    if mevcut_kullanici and mevcut_kullanici.clinic_id:
        clinic = db.query(Clinic).filter(Clinic.id == mevcut_kullanici.clinic_id).first()
        if clinic:
            check_tenant_mutation_access(clinic, request_method=request.method)



# Alias Exports
get_db = veritabani_oturumu_al
require_admin = mevcut_admin_getir
require_owner = mevcut_owner_getir
require_platform_admin = mevcut_platform_admin_getir
require_staff_or_admin = mevcut_personel_getir
require_staff_doctor_or_admin = mevcut_personel_veya_doktor_getir
require_doctor = mevcut_doktor_getir



