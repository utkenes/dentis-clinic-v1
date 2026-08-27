"""
Kimlik Doğrulama API Uç Noktaları.

Bu modül /auth/register, /auth/login ve /auth/me uç noktalarını sunar.
"""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db.session import veritabani_oturumu_al
from app.schemas.auth import KullaniciKayitIstegi, GirisIstegi, KullaniciProfilCevabi
from app.schemas.token import Token
from app.schemas.user import UserResponse
from app.services.auth_service import kullanici_kaydet, kullanici_kimlik_dogrula
from app.core.security import erisim_tokeni_olustur
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User

router = APIRouter()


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
    giris_veri: GirisIstegi,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Kullanıcı e-posta ve şifre ile giriş yapar, geçerli bir JWT token elde eder.
    """
    kullanici = kullanici_kimlik_dogrula(
        db=db,
        email=giris_veri.email,
        sifre=giris_veri.password,
        klinik_id=giris_veri.clinic_id,
    )
    if not kullanici:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Hatalı e-posta adresi veya şifre.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # JWT İçeriğine kullanıcı id'si, rolü ve bağlı olduğu klinik_id eklenir
    access_token = erisim_tokeni_olustur(
        veri={
            "sub": str(kullanici.id),
            "role": kullanici.role.value,
            "clinic_id": kullanici.clinic_id,
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login/form", response_model=Token, include_in_schema=False)
def giris_yap_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Swagger UI / OpenAPI dokümantasyon uyumu için OAuth2 Form giriş uç noktası.
    """
    kullanici = kullanici_kimlik_dogrula(
        db=db,
        email=form_data.username,
        sifre=form_data.password,
    )
    if not kullanici:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Hatalı e-posta adresi veya şifre.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = erisim_tokeni_olustur(
        veri={
            "sub": str(kullanici.id),
            "role": kullanici.role.value,
            "clinic_id": kullanici.clinic_id,
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=KullaniciProfilCevabi)
def mevcut_kullanici_bilgisi_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Oturum açmış geçerli kullanıcının profil bilgilerini ve (varsa) hasta profilini döndürür.
    """
    return mevcut_kullanici
