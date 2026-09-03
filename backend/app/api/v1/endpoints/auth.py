from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.schemas.auth import KullaniciKayitIstegi, GirisIstegi, KullaniciProfilCevabi
from app.schemas.token import Token
from app.schemas.user import UserResponse
from app.services.auth_service import kullanici_kaydet, kullanici_kimlik_dogrula
from app.services.password_reset_service import request_password_reset, reset_password_with_token
from app.core.security import erisim_tokeni_olustur
from app.core.rate_limiter import auth_rate_limiter, password_reset_rate_limiter
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User

router = APIRouter()


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def kullanici_kayit_ol(
    kayit_veri: KullaniciKayitIstegi,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Yeni kullanıcı kaydı (Hasta, Personel veya Admin) oluşturur.
    Dahili `clinic_id` kabul edilmez; klinik ilişkilendirmesi `clinic_code` ile çözümlenir.
    """
    yeni_kullanici = kullanici_kaydet(db=db, kayit_veri=kayit_veri)
    return yeni_kullanici


@router.post("/login", response_model=Token)
def giris_yap(
    request: Request,
    giris_veri: GirisIstegi,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Kullanıcı e-posta ve şifre ile giriş yapar, geçerli bir JWT token elde eder.
    Rate limit ve hesap kilitleme korumalıdır.
    """
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"login:{client_ip}:{giris_veri.email.strip().lower()}"
    auth_rate_limiter.check_rate_limit(rate_key)

    kullanici = kullanici_kimlik_dogrula(
        db=db,
        email=giris_veri.email,
        sifre=giris_veri.password,
        klinik_id=giris_veri.clinic_id,
    )
    if not kullanici:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_CREDENTIALS: Hatalı e-posta adresi veya şifre.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    auth_rate_limiter.reset_key(rate_key)

    # JWT İçeriğine kullanıcı id'si, rolü, bağlı olduğu klinik_id ve auth_version eklenir
    access_token = erisim_tokeni_olustur(
        veri={
            "sub": str(kullanici.id),
            "role": kullanici.role.value,
            "clinic_id": kullanici.clinic_id,
            "auth_version": kullanici.auth_version,
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login/form", response_model=Token, include_in_schema=False)
def giris_yap_form(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Swagger UI / OpenAPI dokümantasyon uyumu için OAuth2 Form giriş uç noktası.
    """
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"login_form:{client_ip}:{form_data.username.strip().lower()}"
    auth_rate_limiter.check_rate_limit(rate_key)

    kullanici = kullanici_kimlik_dogrula(
        db=db,
        email=form_data.username,
        sifre=form_data.password,
    )
    if not kullanici:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_CREDENTIALS: Hatalı e-posta adresi veya şifre.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    auth_rate_limiter.reset_key(rate_key)

    access_token = erisim_tokeni_olustur(
        veri={
            "sub": str(kullanici.id),
            "role": kullanici.role.value,
            "clinic_id": kullanici.clinic_id,
            "auth_version": kullanici.auth_version,
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/password-reset-request")
def sifre_sifirlama_talebi(
    request: Request,
    data: PasswordResetRequest,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Kullanıcı e-postası için güvenli şifre sıfırlama bağlantısı üretir.
    Plaintext token KESİNLİKLE veritabanı veya loglara yazılmaz.
    Rate limit korumalıdır.
    """
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"pwd_reset_req:{client_ip}:{data.email.strip().lower()}"
    password_reset_rate_limiter.check_rate_limit(rate_key)

    return request_password_reset(db=db, email=data.email, request_ip=client_ip)


@router.post("/password-reset-confirm")
def sifre_sifirlama_onayla(
    request: Request,
    data: PasswordResetConfirm,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Plaintext token hash'i ile yeni şifreyi belirler ve kullanıcının `auth_version`
    değerini artırarak mevcut tüm oturumlarını anında iptal eder.
    Rate limit korumalıdır.
    """
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"pwd_reset_confirm:{client_ip}"
    password_reset_rate_limiter.check_rate_limit(rate_key)

    return reset_password_with_token(db=db, token=data.token, new_password=data.new_password)


@router.get("/me", response_model=KullaniciProfilCevabi)
def mevcut_kullanici_bilgisi_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Oturum açmış geçerli kullanıcının profil bilgilerini ve (varsa) hasta profilini döndürür.
    """
    return mevcut_kullanici

