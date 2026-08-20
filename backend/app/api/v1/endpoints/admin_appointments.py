"""
Yönetim (Admin & Staff) Randevu Uç Noktası.

Bu modül /admin/appointments uç noktasını yönetir.
"""

from typing import List, Optional, Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir
from app.models.user import User
from app.models.appointment import AppointmentStatus
from app.schemas.appointment import RandevuCevabi, RandevuDurumGuncelleIstegi
from app.services import appointment_service

router = APIRouter()


@router.get("", response_model=List[RandevuCevabi])
def klinik_randevularini_listele(
    date: Optional[str] = Query(None, description="Tarih filtresi (YYYY-MM-DD)"),
    doctor_id: Optional[int] = Query(None, description="Doktor ID filtresi"),
    status: Optional[AppointmentStatus] = Query(None, description="Randevu durumu filtresi"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Oturum açmış personelin/adminin kliniğine ait randevuları listeler.
    Multi-tenant izolasyonu: Klinik ID token/oturum kullanıcısından türetilir.
    """
    return appointment_service.klinik_randevularini_getir(
        db=db,
        klinik_id=mevcut_personel.clinic_id,
        tarih=date,
        doktor_id=doctor_id,
        status=status,
    )


@router.patch("/{appointment_id}/status", response_model=RandevuCevabi)
def randevu_durumu_guncelle(
    appointment_id: int,
    durum_veri: RandevuDurumGuncelleIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Yetkili klinik personeli veya yöneticisi tarafından randevu durumunu günceller.
    Durum geçiş kuralları (State Machine) uygulanır. Geçersiz geçişlerde 409 Conflict döner.
    """
    return appointment_service.randevu_durumu_guncelle(
        db=db,
        kullanici=mevcut_personel,
        randevu_id=appointment_id,
        yeni_durum=durum_veri.status,
    )
