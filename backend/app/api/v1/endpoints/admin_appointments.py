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
from app.schemas.appointment import (
    RandevuCevabi,
    RandevuDurumGuncelleIstegi,
    AppointmentRescheduleRequest,
    AppointmentCancelRequest,
)
from app.services import appointment_service, appointment_operations_service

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


@router.post("/{appointment_id}/reschedule", response_model=RandevuCevabi)
def randevu_yeniden_planla(
    appointment_id: int,
    reschedule_req: AppointmentRescheduleRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Randevunun tarih ve saatini yeniden planlar (Reschedule Workflow).
    Çakışma kontrolleri ve admin override desteği sunar.
    """
    return appointment_operations_service.reschedule_appointment(
        db=db,
        clinic_id=mevcut_personel.clinic_id,
        appointment_id=appointment_id,
        new_start_datetime=reschedule_req.new_start_datetime,
        new_end_datetime=reschedule_req.new_end_datetime,
        reschedule_reason=reschedule_req.reschedule_reason,
        current_user=mevcut_personel,
        is_admin_override=reschedule_req.is_admin_override or False,
        override_reason=reschedule_req.override_reason,
    )


@router.post("/{appointment_id}/cancel", response_model=RandevuCevabi)
def randevu_iptal_et(
    appointment_id: int,
    cancel_req: AppointmentCancelRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Randevuyu gerekçe belirterek iptal eder (Cancellation Reason System).
    """
    return appointment_operations_service.cancel_appointment_op(
        db=db,
        clinic_id=mevcut_personel.clinic_id,
        appointment_id=appointment_id,
        current_user=mevcut_personel,
        cancellation_reason=cancel_req.cancellation_reason.value if cancel_req.cancellation_reason else None,
        cancellation_note=cancel_req.cancellation_note,
    )

