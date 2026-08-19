"""
Hasta Randevu İşlemleri API Uç Noktaları.

Bu modül /appointments, /appointments/me, /appointments/{id} ve /appointments/{id}/cancel uç noktalarını yönetir.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, mevcut_hasta_getir
from app.models.user import User
from app.schemas.appointment import RandevuOlusturIstegi, RandevuCevabi
from app.services import appointment_service

router = APIRouter()


@router.post("", response_model=RandevuCevabi, status_code=status.HTTP_201_CREATED)
def randevu_olustur(
    randevu_veri: RandevuOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hasta kullanıcısı için güvenli yeni randevu oluşturur.
    Bitiş süresi sunucu tarafında hizmet süresi ile hesaplanır.
    Veritabanı satır kilitleme (FOR UPDATE) ile çift rezerve önlenir.
    """
    return appointment_service.randevu_olustur(
        db=db, kullanici=mevcut_kullanici, randevu_veri=randevu_veri
    )


@router.get("/me", response_model=List[RandevuCevabi])
def randevularimi_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hasta kullanıcısının kendi randevularını listeler.
    """
    return appointment_service.randevularimi_getir(db=db, kullanici=mevcut_kullanici)


@router.get("/{appointment_id}", response_model=RandevuCevabi)
def randevu_detayi_getir(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Randevu detaylarını getirir (Hasta veya Yetkili Personel/Admin).
    """
    return appointment_service.randevu_detayini_getir(
        db=db, kullanici=mevcut_kullanici, randevu_id=appointment_id
    )


@router.post("/{appointment_id}/cancel", response_model=RandevuCevabi)
def randevu_iptal_et(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hasta kullanıcısının kendi randevusunu iptal eder. Soft state change uygulanır.
    İptal edilen randevu zaman slotlarını serbest bırakır.
    """
    return appointment_service.randevu_iptal_et(
        db=db, kullanici=mevcut_kullanici, randevu_id=appointment_id
    )
