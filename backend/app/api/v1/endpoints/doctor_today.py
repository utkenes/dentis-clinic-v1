from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_doctor
from app.models.doctor import Doctor
from app.schemas.phase15 import (
    DoctorTodayResponse,
    OperationalAppointmentResponse,
)
from app.services import appointment_operations_service

router = APIRouter()


@router.get("/today", response_model=DoctorTodayResponse)
def doktorun_bugunku_hastalari(
    target_date: Optional[str] = Query(None, description="YYYY-MM-DD formatında hedef tarih"),
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    parsed_date = None
    if target_date:
        try:
            parsed_date = date.fromisoformat(target_date)
        except ValueError:
            pass

    return appointment_operations_service.get_doctor_today_appointments(
        db=db,
        clinic_id=current_doctor.clinic_id,
        doctor_id=current_doctor.id,
        target_date=parsed_date,
    )


@router.patch("/appointments/{id}/start-treatment", response_model=OperationalAppointmentResponse)
def doktor_tedaviye_basla(
    id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    app = appointment_operations_service.start_treatment(
        db=db,
        clinic_id=current_doctor.clinic_id,
        appointment_id=id,
        current_user=current_doctor.user,
        doctor_id=current_doctor.id,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)


@router.patch("/appointments/{id}/complete", response_model=OperationalAppointmentResponse)
def doktor_tedaviyi_tamamla(
    id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    app = appointment_operations_service.complete_treatment(
        db=db,
        clinic_id=current_doctor.clinic_id,
        appointment_id=id,
        current_user=current_doctor.user,
        doctor_id=current_doctor.id,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)
