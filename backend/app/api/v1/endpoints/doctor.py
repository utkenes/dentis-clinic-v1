"""
Doktor Portalı API Uç Noktaları.
"""

from typing import List, Optional, Any
from datetime import date as date_type, datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, mevcut_doktor_getir
from app.models.user import User
from app.models.doctor import Doctor
from app.models.schedule import TimeOffStatus
from app.schemas.appointment import RandevuCevabi
from app.schemas.availability import MusaittikYaniti
from app.schemas.clinical import (
    ClinicalNoteCreate,
    ClinicalNoteResponse,
    ClinicalProcedureCreate,
    ClinicalProcedureResponse,
)
from app.schemas.doctor_portal import (
    DoctorDashboardResponse,
    DoctorRescheduleRequest,
    DoctorStatusUpdateRequest,
    TimeOffRequestCreate,
    TimeOffRequestResponse,
    DoctorScheduleResponse,
    DoctorProfileResponse,
    DoctorProfileUpdateRequest,
    PatientQuickViewResponse,
)
from app.services import doctor_service, availability_service, clinical_service

router = APIRouter()


@router.get("/dashboard", response_model=DoctorDashboardResponse)
def doktor_dashboard_getir(
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktorun kişisel gösterge paneli (dashboard) özetini getirir.
    """
    return doctor_service.get_doctor_dashboard(db, doktor)


@router.get("/appointments", response_model=List[RandevuCevabi])
def doktor_randevularini_getir(
    date_val: Optional[date_type] = Query(None, alias="date"),
    date_from: Optional[date_type] = Query(None, alias="date_from"),
    date_to: Optional[date_type] = Query(None, alias="date_to"),
    status_val: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktorun randevularını filtreli olarak listeler.
    """
    return doctor_service.get_doctor_appointments(
        db, doktor, date_val=date_val, date_from=date_from, date_to=date_to, status_val=status_val
    )


from app.schemas.appointment import CalendarEventResponse
from app.services import appointment_service
from datetime import timezone

@router.get("/calendar", response_model=List[CalendarEventResponse])
def doktor_takvim_randevularini_getir(
    start: str = Query(..., description="Başlangıç tarihi (YYYY-MM-DD veya ISO)"),
    end: str = Query(..., description="Bitiş tarihi (YYYY-MM-DD veya ISO)"),
    service_id: Optional[int] = Query(None, description="Hizmet ID filtresi"),
    room_id: Optional[int] = Query(None, description="Tedavi Odası ID filtresi"),
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktor için yetkili takvim randevu verilerini getirir (Sadece kendi randevuları).
    Maksimum aralık: 62 gün.
    """
    try:
        s_clean = start.replace(" ", "+")
        e_clean = end.replace(" ", "+")
        start_dt = datetime.fromisoformat(s_clean) if "T" in s_clean else datetime.combine(datetime.strptime(s_clean[:10], "%Y-%m-%d").date(), datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt = datetime.fromisoformat(e_clean) if "T" in e_clean else datetime.combine(datetime.strptime(e_clean[:10], "%Y-%m-%d").date(), datetime.max.time()).replace(tzinfo=timezone.utc)
    except ValueError:
        raise HTTPException(status_code=400, detail="Geçersiz tarih formatı. YYYY-MM-DD veya ISO formatı bekleniyor.")


    return appointment_service.get_calendar_events(
        db=db,
        clinic_id=doktor.clinic_id,
        start_dt=start_dt,
        end_dt=end_dt,
        doctor_id=doktor.id,
        service_id=service_id,
        room_id=room_id,
    )



@router.get("/appointments/{appointment_id}", response_model=RandevuCevabi)
def doktor_randevu_detay_getir(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktorun belirli bir randevu detayını getirir.
    """
    return doctor_service.get_doctor_appointment_detail(db, doktor, appointment_id)


@router.patch("/appointments/{appointment_id}/status", response_model=RandevuCevabi)
def doktor_randevu_durumu_guncelle(
    appointment_id: int,
    istek: DoctorStatusUpdateRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun kendi randevu durumunu güncellemesini sağlar (COMPLETED, NO_SHOW, CANCELLED).
    """
    return doctor_service.update_doctor_appointment_status(
        db=db,
        doctor=doktor,
        appointment_id=appointment_id,
        target_status=istek.status,
        reason=istek.reason,
        actor_user_id=mevcut_kullanici.id,
    )


@router.patch("/appointments/{appointment_id}/reschedule", response_model=RandevuCevabi)
def doktor_randevu_ertelle(
    appointment_id: int,
    istek: DoctorRescheduleRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun kendi randevusunun tarih ve saatini değiştirmesini (reschedule) sağlar.
    """
    return doctor_service.reschedule_doctor_appointment(
        db=db,
        doctor=doktor,
        appointment_id=appointment_id,
        target_date_str=istek.date,
        target_start_time_str=istek.start_time,
        reason=istek.reason,
        actor_user_id=mevcut_kullanici.id,
    )


@router.get("/availability", response_model=MusaittikYaniti)
def doktor_musaittik_getir(
    service_id: int = Query(..., description="Hizmet ID"),
    date_val: date_type = Query(..., alias="date", description="Hedef tarih YYYY-MM-DD"),
    exclude_appointment_id: Optional[int] = Query(None, description="Hariç tutulacak randevu ID"),
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktor için seçilen tarih ve hizmet doğrultusunda alınabilir randevu slotlarını döner.
    """
    return availability_service.uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=doktor.clinic_id,
        doktor_id=doktor.id,
        hizmet_id=service_id,
        hedef_tarih=date_val,
        exclude_appointment_id=exclude_appointment_id,
    )


@router.post("/time-off-requests", response_model=TimeOffRequestResponse, status_code=status.HTTP_201_CREATED)
def doktor_izin_talebi_olustur(
    istek: TimeOffRequestCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun yeni bir izin / time-off talebi oluşturmasını sağlar.
    """
    time_off = doctor_service.create_time_off_request(
        db=db,
        doctor=doktor,
        start_at=istek.start_at,
        end_at=istek.end_at,
        reason=istek.reason,
        actor_user_id=mevcut_kullanici.id,
    )
    return doctor_service.format_time_off_response(db, time_off)


@router.get("/time-off-requests", response_model=List[TimeOffRequestResponse])
def doktor_izin_taleplerini_getir(
    status_val: Optional[TimeOffStatus] = Query(None, alias="status"),
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktorun kendi izin taleplerini listeler.
    """
    return doctor_service.get_doctor_time_off_requests(db, doktor, status_val=status_val)


@router.patch("/time-off-requests/{id}/cancel", response_model=TimeOffRequestResponse)
def doktor_izin_talebini_iptal_et(
    id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun bekleyen (PENDING) kendi izin talebini iptal etmesini sağlar.
    """
    time_off = doctor_service.cancel_doctor_time_off_request(
        db=db,
        doctor=doktor,
        request_id=id,
        actor_user_id=mevcut_kullanici.id,
    )
    return doctor_service.format_time_off_response(db, time_off)


@router.get("/schedule", response_model=DoctorScheduleResponse)
def doktor_takvimini_getir(
    date_from: Optional[date_type] = Query(None, alias="date_from"),
    date_to: Optional[date_type] = Query(None, alias="date_to"),
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun çalışma saatlerini, randevularını ve onaylı izinlerini takvim formatında getirir.
    """
    return doctor_service.get_doctor_schedule(db, doktor, date_from=date_from, date_to=date_to)


@router.get("/patients/{patient_id}", response_model=PatientQuickViewResponse)
def doktor_hasta_ozeti_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun randevulu hastasına ait klinik ve iletişim özet verilerini getirir.
    """
    return doctor_service.get_patient_quick_view(db, doktor, patient_id)


@router.post("/patients/{patient_id}/notes", response_model=ClinicalNoteResponse, status_code=status.HTTP_201_CREATED)
def doktor_klinik_not_ekle(
    patient_id: int,
    note_in: ClinicalNoteCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun yetkili hastasına klinik not eklemesini sağlar.
    """
    # Hasta erişim kontrolü
    doctor_service.get_patient_quick_view(db, doktor, patient_id)
    return clinical_service.create_clinical_note(db, doktor.clinic_id, patient_id, note_in, mevcut_kullanici)


@router.post("/patients/{patient_id}/procedures", response_model=ClinicalProcedureResponse, status_code=status.HTTP_201_CREATED)
def doktor_islem_kaydet(
    patient_id: int,
    procedure_in: ClinicalProcedureCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun yetkili hastasına yapılan tedavi işlemini kaydetmesini sağlar.
    """
    # Hasta erişim kontrolü
    doctor_service.get_patient_quick_view(db, doktor, patient_id)
    return clinical_service.record_clinical_procedure(db, doktor.clinic_id, patient_id, procedure_in, mevcut_kullanici)


@router.get("/profile", response_model=DoctorProfileResponse)
def doktor_profil_getir(
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Doktorun kendi profil bilgilerini getirir.
    """
    return doctor_service.get_doctor_profile(db, doktor, mevcut_kullanici)


@router.patch("/profile", response_model=DoctorProfileResponse)
def doktor_profil_guncelle(
    istek: DoctorProfileUpdateRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun güvenli kişisel profil alanlarını (biyografi, resim URL) güncellemesini sağlar.
    """
    return doctor_service.update_doctor_profile(
        db=db,
        doctor=doktor,
        user=mevcut_kullanici,
        bio=istek.bio,
        image_url=istek.image_url,
    )
