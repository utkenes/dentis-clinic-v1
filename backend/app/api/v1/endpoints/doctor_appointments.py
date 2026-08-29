"""
Doktor Portal Hızlı Randevu ve Hasta Uç Noktaları.
"""

from typing import List, Any
from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir
from app.models.doctor import Doctor
from app.schemas.doctor_quick_appointment import (
    PatientSearchResult,
    QuickPatientCreate,
    DoctorSlotResponse,
    DoctorQuickAppointmentCreate,
    DoctorQuickAppointmentResponse,
)
from app.services import doctor_quick_appointment_service

router = APIRouter()


@router.get("/patients/search", response_model=List[PatientSearchResult])
def hasta_ara(
    q: str = Query("", description="Hasta adı, soyadı, telefon veya e-posta ile arama terimi"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun klinik özelinde hastalarını listeler ve arar.
    """
    hastalar = doctor_quick_appointment_service.search_clinic_patients(
        db=db, doctor=mevcut_doktor, query_str=q
    )
    return hastalar


@router.post("/patients/quick-create", response_model=PatientSearchResult, status_code=status.HTTP_201_CREATED)
def hizli_hasta_olustur(
    payload: QuickPatientCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktor portalından hızlı hasta kaydı oluşturur.
    """
    yeni_hasta = doctor_quick_appointment_service.quick_create_patient(
        db=db, doctor=mevcut_doktor, payload=payload
    )
    return yeni_hasta


@router.get("/availability", response_model=List[DoctorSlotResponse])
def doktor_musaitlik_getir(
    date: date = Query(..., description="Müsaitlik tarihi YYYY-MM-DD"),
    service_id: int = Query(..., description="Alınacak hizmet ID'si"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktor için merkezi randevu motoru üzerinden uygun saat dilimlerini hesaplar.
    """
    saatler = doctor_quick_appointment_service.get_doctor_availability(
        db=db, doctor=mevcut_doktor, target_date=date, service_id=service_id
    )
    return saatler


@router.post("/appointments", response_model=DoctorQuickAppointmentResponse, status_code=status.HTTP_201_CREATED)
def hizli_randevu_olustur(
    payload: DoctorQuickAppointmentCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Giriş yapmış doktor adına hızlı randevu oluşturur.
    Güvenlik: doctor_id ve clinic_id parametreleri istemciden kabul edilmez, oturum açmış doktodan türetilir.
    """
    randevu = doctor_quick_appointment_service.create_quick_appointment(
        db=db, doctor=mevcut_doktor, payload=payload
    )
    return randevu
