from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_staff_or_admin, require_staff_doctor_or_admin, get_user_clinic_id


from app.models.user import User
from app.schemas.phase15 import (
    OperationsBoardResponse,
    OperationalAppointmentResponse,
    PatientCheckInInput,
    RoomAssignmentInput,
)
from app.services import appointment_operations_service

router = APIRouter()


@router.get("/operations/today", response_model=OperationsBoardResponse)
def gunluk_operasyon_panosunu_getir(
    target_date: Optional[str] = Query(None, description="YYYY-MM-DD formatında hedef tarih"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    parsed_date = None
    if target_date:
        try:
            parsed_date = date.fromisoformat(target_date)
        except ValueError:
            pass

    return appointment_operations_service.get_daily_operations_board(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        target_date=parsed_date,
    )


@router.post("/appointments/{id}/check-in", response_model=OperationalAppointmentResponse)
def hasta_check_in_yap(
    id: int,
    payload: PatientCheckInInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    app = appointment_operations_service.check_in_patient(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        appointment_id=id,
        current_user=current_user,
        arrival_note=payload.arrival_note,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)


@router.patch("/appointments/{id}/waiting", response_model=OperationalAppointmentResponse)
def hastayi_bekleme_alanina_al(
    id: int,
    payload: PatientCheckInInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    app = appointment_operations_service.move_to_waiting(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        appointment_id=id,
        current_user=current_user,
        note=payload.arrival_note,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)


@router.patch("/appointments/{id}/room", response_model=OperationalAppointmentResponse)
def randevuya_koltuk_oda_ata(
    id: int,
    payload: RoomAssignmentInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    app = appointment_operations_service.assign_treatment_room(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        appointment_id=id,
        treatment_room_id=payload.treatment_room_id,
        current_user=current_user,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)


@router.patch("/appointments/{id}/no-show", response_model=OperationalAppointmentResponse)
def randevuyu_gelmedi_isaretle(
    id: int,
    payload: PatientCheckInInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    app = appointment_operations_service.mark_no_show(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        appointment_id=id,
        current_user=current_user,
        no_show_note=payload.arrival_note,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)


@router.patch("/appointments/{id}/cancel", response_model=OperationalAppointmentResponse)
def randevuyu_iptal_et(
    id: int,
    payload: PatientCheckInInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    app = appointment_operations_service.cancel_appointment_op(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        appointment_id=id,
        current_user=current_user,
        cancellation_reason=payload.arrival_note,
    )
    now_utc = appointment_operations_service.ensure_utc(app.updated_at)
    return appointment_operations_service.to_operational_response(app, now_utc)
