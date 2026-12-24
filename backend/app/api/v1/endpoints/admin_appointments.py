"""
Yönetim (Admin & Staff) Randevu Uç Noktası.

Bu modül /admin/appointments uç noktasını yönetir.
"""

from typing import List, Optional, Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, get_user_clinic_id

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
        klinik_id=get_user_clinic_id(mevcut_personel, db),
        tarih=date,
        doktor_id=doctor_id,
        status=status,
    )


from app.schemas.appointment import CalendarEventResponse
from datetime import datetime, timezone

@router.get("/calendar", response_model=List[CalendarEventResponse])
def admin_takvim_randevularini_getir(
    start: str = Query(..., description="Başlangıç tarihi (YYYY-MM-DD veya ISO)"),
    end: str = Query(..., description="Bitiş tarihi (YYYY-MM-DD veya ISO)"),
    doctor_id: Optional[int] = Query(None, description="Doktor ID filtresi"),
    service_id: Optional[int] = Query(None, description="Hizmet ID filtresi"),
    room_id: Optional[int] = Query(None, description="Tedavi Odası ID filtresi"),
    status: Optional[AppointmentStatus] = Query(None, description="Randevu durumu filtresi"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Range-bound takvim randevu verilerini getirir (Admin/Staff).
    Maksimum aralık: 62 gün.
    """
    try:
        s_clean = start.replace(" ", "+")
        e_clean = end.replace(" ", "+")
        start_dt = datetime.fromisoformat(s_clean) if "T" in s_clean else datetime.combine(datetime.strptime(s_clean[:10], "%Y-%m-%d").date(), datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt = datetime.fromisoformat(e_clean) if "T" in e_clean else datetime.combine(datetime.strptime(e_clean[:10], "%Y-%m-%d").date(), datetime.max.time()).replace(tzinfo=timezone.utc)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Geçersiz tarih formatı. YYYY-MM-DD veya ISO formatı bekleniyor.")


    return appointment_service.get_calendar_events(
        db=db,
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        start_dt=start_dt,
        end_dt=end_dt,
        doctor_id=doctor_id,
        service_id=service_id,
        room_id=room_id,
        status_filter=status,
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
        clinic_id=get_user_clinic_id(mevcut_personel, db),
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
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        appointment_id=appointment_id,
        current_user=mevcut_personel,
        cancellation_reason=cancel_req.cancellation_reason.value if cancel_req.cancellation_reason else None,
        cancellation_note=cancel_req.cancellation_note,
    )

