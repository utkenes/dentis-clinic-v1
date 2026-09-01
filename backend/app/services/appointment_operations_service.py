from datetime import datetime, date, timezone
from typing import List, Optional, Tuple
from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.appointment import Appointment, AppointmentStatus
from app.models.treatment_room import TreatmentRoom
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.phase15 import (
    OperationalAppointmentResponse,
    OperationsSummaryResponse,
    OperationsBoardResponse,
    DoctorTodayResponse,
)
from app.schemas.patient import PatientResponse
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.schemas.treatment_room import TreatmentRoomResponse
from app.services import audit_service


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def validate_room_availability(
    db: Session,
    clinic_id: int,
    treatment_room_id: int,
    appointment_id: int,
    start_datetime: datetime,
    end_datetime: datetime,
):
    """
    Dual-level room conflict check:
    1. Scheduled interval overlap check (future room assignment overlaps).
    2. Active live occupancy check (room currently occupied by another IN_TREATMENT or active WAITING patient).
    """
    room = db.query(TreatmentRoom).filter(
        TreatmentRoom.id == treatment_room_id,
        TreatmentRoom.clinic_id == clinic_id
    ).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Seçilen tedavi odası/koltuğu bulunamadı."
        )
    if not room.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{room.name}' isimli tedavi odası pasif durumdadır."
        )

    start_dt = ensure_utc(start_datetime)
    end_dt = ensure_utc(end_datetime)

    # 1. Scheduled interval overlap check
    active_statuses = [
        AppointmentStatus.PENDING,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.ARRIVED,
        AppointmentStatus.WAITING,
        AppointmentStatus.IN_TREATMENT,
    ]
    overlap_appointment = db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.treatment_room_id == treatment_room_id,
        Appointment.id != appointment_id,
        Appointment.status.in_(active_statuses),
        Appointment.start_datetime < end_dt,
        Appointment.end_datetime > start_dt,
    ).first()

    if overlap_appointment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{room.name}' koltuğu belirtilen saat aralığında (Randevu #{overlap_appointment.id}) doludur."
        )

    # 2. Live active occupancy check: room currently occupied in real-time by IN_TREATMENT or WAITING appointment
    live_occupied = db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.treatment_room_id == treatment_room_id,
        Appointment.id != appointment_id,
        Appointment.status.in_([AppointmentStatus.IN_TREATMENT, AppointmentStatus.WAITING]),
    ).first()

    if live_occupied:
        status_label = "İşlemde" if live_occupied.status == AppointmentStatus.IN_TREATMENT else "Bekliyor"
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{room.name}' koltuğu şu anda canlı olarak dolu (Randevu #{live_occupied.id} - {status_label})."
        )


def check_in_patient(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    arrival_note: Optional[str] = None
) -> Appointment:
    """
    Patient Check-In: Transition CONFIRMED -> ARRIVED.
    Records arrived_at and checked_in_by_user_id.
    """
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    ).with_for_update().first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.status != AppointmentStatus.CONFIRMED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Check-In yapmak için randevu CONFIRMED statüsünde olmalıdır. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.ARRIVED
    appointment.arrived_at = now_utc
    appointment.checked_in_by_user_id = current_user.id
    if arrival_note:
        appointment.arrival_note = arrival_note.strip()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="PATIENT_CHECKED_IN",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={"arrived_at": now_utc.isoformat(), "arrival_note": arrival_note}
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def move_to_waiting(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    note: Optional[str] = None
) -> Appointment:
    """
    Transition ARRIVED -> WAITING.
    Records waiting_started_at.
    """
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    ).with_for_update().first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.status != AppointmentStatus.ARRIVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bekleme alanına almak için randevu ARRIVED statüsünde olmalıdır. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.WAITING
    appointment.waiting_started_at = now_utc
    if note:
        appointment.arrival_note = note.strip()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="APPOINTMENT_MARKED_WAITING",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={"waiting_started_at": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def assign_treatment_room(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    treatment_room_id: Optional[int],
    current_user: User
) -> Appointment:
    """
    Assign or change treatment room with dual overlap validation.
    """
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    ).with_for_update().first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    old_room_id = appointment.treatment_room_id

    if treatment_room_id is not None:
        validate_room_availability(
            db=db,
            clinic_id=clinic_id,
            treatment_room_id=treatment_room_id,
            appointment_id=appointment.id,
            start_datetime=appointment.start_datetime,
            end_datetime=appointment.end_datetime,
        )

    appointment.treatment_room_id = treatment_room_id

    action = "TREATMENT_ROOM_CHANGED" if old_room_id else "TREATMENT_ROOM_ASSIGNED"
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action=action,
        entity_type="appointment",
        entity_id=appointment.id,
        old_values={"treatment_room_id": old_room_id},
        new_values={"treatment_room_id": treatment_room_id}
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def start_treatment(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    doctor_id: Optional[int] = None
) -> Appointment:
    """
    Start Treatment: Transition WAITING or ARRIVED -> IN_TREATMENT.
    Doctor ownership verified if doctor_id provided.
    """
    query = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    )
    if doctor_id:
        query = query.filter(Appointment.doctor_id == doctor_id)

    appointment = query.with_for_update().first()
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı veya bu doktora ait değil.")

    if appointment.status not in [AppointmentStatus.WAITING, AppointmentStatus.ARRIVED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tedaviye başlamak için randevu WAITING veya ARRIVED statüsünde olmalıdır. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.IN_TREATMENT
    appointment.treatment_started_at = now_utc

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="TREATMENT_STARTED",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={"treatment_started_at": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def complete_treatment(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    doctor_id: Optional[int] = None
) -> Appointment:
    """
    Complete Appointment: Primary path IN_TREATMENT -> COMPLETED.
    Controlled legacy exception helper allows CONFIRMED -> COMPLETED.
    """
    query = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    )
    if doctor_id:
        query = query.filter(Appointment.doctor_id == doctor_id)

    appointment = query.with_for_update().first()
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı veya bu doktora ait değil.")

    if appointment.status not in [AppointmentStatus.IN_TREATMENT, AppointmentStatus.CONFIRMED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Randevuyu tamamlamak için IN_TREATMENT statüsünde olmalıdır. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.COMPLETED
    appointment.completed_at = now_utc

    # Phase 16: Auto-close any active instrument set usage for this appointment
    from app.models.sterilization import InstrumentSetUsage, InstrumentSet, InstrumentSetStatus
    active_usages = (
        db.query(InstrumentSetUsage)
        .filter(
            InstrumentSetUsage.clinic_id == clinic_id,
            InstrumentSetUsage.appointment_id == appointment.id,
            InstrumentSetUsage.completed_at == None,
        )
        .all()
    )
    for u in active_usages:
        u.completed_at = now_utc
        set_obj = (
            db.query(InstrumentSet)
            .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == u.instrument_set_id)
            .with_for_update()
            .first()
        )
        if set_obj and set_obj.status == InstrumentSetStatus.IN_USE:
            set_obj.status = InstrumentSetStatus.USED_DIRTY

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="APPOINTMENT_COMPLETED",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={"completed_at": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(appointment)
    return appointment



def mark_no_show(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    no_show_note: Optional[str] = None
) -> Appointment:
    """
    Mark No Show: Transition CONFIRMED, ARRIVED, WAITING -> NO_SHOW.
    """
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    ).with_for_update().first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.status not in [AppointmentStatus.CONFIRMED, AppointmentStatus.ARRIVED, AppointmentStatus.WAITING, AppointmentStatus.PENDING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Gelmedi işaretlemek için randevu aktif durumda olmalıdır. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.NO_SHOW
    appointment.no_show_at = now_utc
    appointment.marked_no_show_by_user_id = current_user.id
    if no_show_note:
        appointment.no_show_note = no_show_note.strip()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="APPOINTMENT_NO_SHOW",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={"no_show_at": now_utc.isoformat(), "note": no_show_note}
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def check_appointment_conflicts(
    db: Session,
    clinic_id: int,
    doctor_id: int,
    patient_id: int,
    start_datetime: datetime,
    end_datetime: datetime,
    exclude_appointment_id: Optional[int] = None,
    is_admin_override: bool = False,
    override_reason: Optional[str] = None,
    actor_user: Optional[User] = None,
):
    """
    Scope-Locked Conflict Validation Strategy:
    Acquires row-level locks on Doctor and Patient rows to guarantee database transaction serialization
    for concurrent appointment requests.
    """
    from app.models.schedule import DoctorSchedule, DoctorTimeOff

    start_dt = ensure_utc(start_datetime)
    end_dt = ensure_utc(end_datetime)

    # 1. Acquire row-level locks on Doctor and Patient rows to serialize concurrent bookings
    doctor = (
        db.query(Doctor)
        .filter(Doctor.id == doctor_id, Doctor.clinic_id == clinic_id)
        .with_for_update()
        .first()
    )
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="DOCTOR_UNAVAILABLE: Doktor bulunamadı."
        )
    if not doctor.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="DOCTOR_UNAVAILABLE: Doktor pasif durumdadır."
        )

    patient = (
        db.query(Patient)
        .filter(Patient.id == patient_id, Patient.clinic_id == clinic_id)
        .with_for_update()
        .first()
    )
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PATIENT_NOT_FOUND: Hasta bulunamadı."
        )

    # If Admin Override requested, validate reason and allow bypass
    if is_admin_override:
        if not override_reason or not override_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ADMIN_OVERRIDE_REASON_REQUIRED: Admin override için açık gerekçe belirtilmelidir."
            )
        if actor_user:
            audit_service.log_audit(
                db=db,
                clinic_id=clinic_id,
                actor_user=actor_user,
                action="ADMIN_OVERRIDE_SCHEDULING",
                entity_type="appointment",
                entity_id=exclude_appointment_id or 0,
                new_values={"override_reason": override_reason, "doctor_id": doctor_id, "start": start_dt.isoformat()}
            )
        return

    # 2. Check Doctor Schedule (Working Hours)
    # Day of week: 0 = Monday, 6 = Sunday
    day_of_week = start_dt.weekday()
    schedule = (
        db.query(DoctorSchedule)
        .filter(
            DoctorSchedule.clinic_id == clinic_id,
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.day_of_week == day_of_week,
            DoctorSchedule.is_active == True,
        )
        .first()
    )
    if schedule:
        # Compare time component
        start_time_str = schedule.start_time
        end_time_str = schedule.end_time
        app_time_str = start_dt.strftime("%H:%M:%S")
        if app_time_str < start_time_str or app_time_str >= end_time_str:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="OUTSIDE_WORKING_HOURS: Randevu saati doktorun çalışma saatleri dışındadır."
            )

    # 3. Check Doctor Time-Off
    time_off = (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.clinic_id == clinic_id,
            DoctorTimeOff.doctor_id == doctor_id,
            DoctorTimeOff.start_datetime < end_dt,
            DoctorTimeOff.end_datetime > start_dt,
        )
        .first()
    )
    if time_off:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"DOCTOR_UNAVAILABLE: Doktor bu zaman aralığında izinlidir ({time_off.reason or 'İzinli'})."
        )

    # 4. Check Active Doctor Overlap (Excluding CANCELLED and NO_SHOW)
    active_statuses = [
        AppointmentStatus.PENDING,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.ARRIVED,
        AppointmentStatus.WAITING,
        AppointmentStatus.IN_TREATMENT,
        AppointmentStatus.COMPLETED,
    ]
    doc_query = db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_(active_statuses),
        Appointment.start_datetime < end_dt,
        Appointment.end_datetime > start_dt,
    )
    if exclude_appointment_id:
        doc_query = doc_query.filter(Appointment.id != exclude_appointment_id)

    doc_conflict = doc_query.first()
    if doc_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"APPOINTMENT_CONFLICT: Doktorun bu saat aralığında çakışan randevusu bulunmaktadır (Randevu #{doc_conflict.id})."
        )

    # 5. Check Active Patient Overlap
    pat_query = db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.patient_id == patient_id,
        Appointment.status.in_(active_statuses),
        Appointment.start_datetime < end_dt,
        Appointment.end_datetime > start_dt,
    )
    if exclude_appointment_id:
        pat_query = pat_query.filter(Appointment.id != exclude_appointment_id)

    pat_conflict = pat_query.first()
    if pat_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"APPOINTMENT_CONFLICT: Hastanın bu saat aralığında başka aktif randevusu bulunmaktadır (Randevu #{pat_conflict.id})."
        )


def reschedule_appointment(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    new_start_datetime: datetime,
    new_end_datetime: Optional[datetime],
    reschedule_reason: str,
    current_user: User,
    is_admin_override: bool = False,
    override_reason: Optional[str] = None,
) -> Appointment:
    """
    Reschedule Appointment Workflow.
    Updates start/end time, records reschedule reason, actor, and logs APPOINTMENT_RESCHEDULED.
    """
    appointment = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.clinic_id == clinic_id)
        .with_for_update()
        .first()
    )
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.status in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tamamlanmış veya iptal edilmiş randevu yeniden planlanamaz. Mevcut statü: {appointment.status.value}"
        )

    start_dt = ensure_utc(new_start_datetime)
    if new_end_datetime:
        end_dt = ensure_utc(new_end_datetime)
    else:
        # Calculate duration from service
        from app.models.service import Service
        service = db.query(Service).filter(Service.id == appointment.service_id).first()
        duration_min = service.duration_minutes if service else 30
        end_dt = start_dt + timedelta(minutes=duration_min)

    # Check conflicts for new time range
    check_appointment_conflicts(
        db=db,
        clinic_id=clinic_id,
        doctor_id=appointment.doctor_id,
        patient_id=appointment.patient_id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        exclude_appointment_id=appointment.id,
        is_admin_override=is_admin_override,
        override_reason=override_reason,
        actor_user=current_user,
    )

    old_start = appointment.start_datetime.isoformat()
    old_end = appointment.end_datetime.isoformat()

    now_utc = datetime.now(timezone.utc)
    appointment.rescheduled_from_appointment_id = appointment.id
    appointment.start_datetime = start_dt
    appointment.end_datetime = end_dt
    appointment.reschedule_reason = reschedule_reason.strip()
    appointment.rescheduled_at = now_utc
    appointment.rescheduled_by_user_id = current_user.id
    if is_admin_override:
        appointment.is_admin_override = True
        appointment.override_reason = override_reason

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="APPOINTMENT_RESCHEDULED",
        entity_type="appointment",
        entity_id=appointment.id,
        old_values={"start_datetime": old_start, "end_datetime": old_end},
        new_values={
            "start_datetime": start_dt.isoformat(),
            "end_datetime": end_dt.isoformat(),
            "reschedule_reason": reschedule_reason,
            "rescheduled_at": now_utc.isoformat(),
        },
    )

    db.commit()
    db.refresh(appointment)
    return appointment


def cancel_appointment_op(
    db: Session,
    clinic_id: int,
    appointment_id: int,
    current_user: User,
    cancellation_reason: Optional[str] = None,
    cancellation_note: Optional[str] = None,
) -> Appointment:
    """
    Cancel Appointment: PENDING, CONFIRMED, ARRIVED, WAITING -> CANCELLED.
    Records cancellation reason, note, timestamp, and actor role.
    """
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == clinic_id
    ).with_for_update().first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.status in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tamamlanmış veya zaten iptal edilmiş randevu tekrar iptal edilemez. Mevcut statü: {appointment.status.value}"
        )

    now_utc = datetime.now(timezone.utc)
    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_at = now_utc
    appointment.cancelled_by_user_id = current_user.id
    appointment.cancelled_by_role = current_user.role.value
    if cancellation_reason:
        appointment.cancellation_reason = cancellation_reason.strip()
    if cancellation_note:
        appointment.arrival_note = cancellation_note.strip()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="APPOINTMENT_CANCELLED",
        entity_type="appointment",
        entity_id=appointment.id,
        new_values={
            "cancelled_at": now_utc.isoformat(),
            "cancellation_reason": cancellation_reason,
            "cancellation_note": cancellation_note,
            "cancelled_by_role": current_user.role.value,
        }
    )

    db.commit()
    db.refresh(appointment)
    return appointment



def to_operational_response(app: Appointment, now_utc: datetime) -> OperationalAppointmentResponse:
    start_dt = ensure_utc(app.start_datetime)
    arrived_at_utc = ensure_utc(app.arrived_at)
    waiting_started_at_utc = ensure_utc(app.waiting_started_at)

    arrival_duration_min = None
    if arrived_at_utc:
        arrival_duration_min = max(0, int((now_utc - arrived_at_utc).total_seconds() // 60))

    waiting_duration_min = None
    if waiting_started_at_utc:
        waiting_duration_min = max(0, int((now_utc - waiting_started_at_utc).total_seconds() // 60))

    is_late = False
    late_min = 0
    if arrived_at_utc and start_dt:
        if arrived_at_utc > start_dt:
            is_late = True
            late_min = int((arrived_at_utc - start_dt).total_seconds() // 60)
    elif start_dt and start_dt < now_utc and app.status in [AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]:
        is_late = True
        late_min = int((now_utc - start_dt).total_seconds() // 60)

    has_med_warning = False
    med_warning_text = None
    if app.patient:
        warnings = []
        allergies = getattr(app.patient, "allergies", None)
        special_conditions = getattr(app.patient, "special_conditions", None)
        if allergies:
            warnings.append(f"Alerji: {allergies}")
        if special_conditions:
            warnings.append(f"Özel Durum: {special_conditions}")
        if warnings:
            has_med_warning = True
            med_warning_text = " | ".join(warnings)

    patient_resp = PatientResponse.model_validate(app.patient) if app.patient else None
    doctor_resp = DoktorCevabi.model_validate(app.doctor) if app.doctor else None
    service_resp = HizmetCevabi.model_validate(app.service) if app.service else None
    room_resp = TreatmentRoomResponse.model_validate(app.treatment_room) if app.treatment_room else None

    return OperationalAppointmentResponse(
        id=app.id,
        clinic_id=app.clinic_id,
        patient_id=app.patient_id,
        doctor_id=app.doctor_id,
        service_id=app.service_id,
        treatment_room_id=app.treatment_room_id,
        start_datetime=app.start_datetime,
        end_datetime=app.end_datetime,
        status=app.status,
        notes=app.notes,
        arrived_at=app.arrived_at,
        checked_in_by_user_id=app.checked_in_by_user_id,
        arrival_note=app.arrival_note,
        waiting_started_at=app.waiting_started_at,
        treatment_started_at=app.treatment_started_at,
        completed_at=app.completed_at,
        cancelled_at=app.cancelled_at,
        cancellation_reason=app.cancellation_reason,
        no_show_at=app.no_show_at,
        no_show_note=app.no_show_note,
        patient=patient_resp,
        doctor=doctor_resp,
        service=service_resp,
        treatment_room=room_resp,
        arrival_duration_minutes=arrival_duration_min,
        waiting_duration_minutes=waiting_duration_min,
        is_late=is_late,
        late_minutes=late_min,
        has_medical_warning=has_med_warning,
        medical_warning_summary=med_warning_text,
    )


def get_daily_operations_board(db: Session, clinic_id: int, target_date: Optional[date] = None) -> OperationsBoardResponse:
    if target_date is None:
        target_date = date.today()

    now_utc = datetime.now(timezone.utc)

    # Fetch today's appointments for clinic
    start_of_day = datetime.combine(target_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    end_of_day = datetime.combine(target_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    appointments = db.query(Appointment).options(
        joinedload(Appointment.patient),
        joinedload(Appointment.doctor),
        joinedload(Appointment.service),
        joinedload(Appointment.treatment_room)
    ).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.start_datetime >= start_of_day,
        Appointment.start_datetime <= end_of_day
    ).order_by(Appointment.start_datetime.asc()).all()

    upcoming, arrived, waiting, in_treatment, completed, no_show, cancelled = [], [], [], [], [], [], []
    wait_times_sec = []

    for app in appointments:
        op_resp = to_operational_response(app, now_utc)

        # Average wait time metric calculation on started/completed
        treatment_started = ensure_utc(app.treatment_started_at)
        waiting_started = ensure_utc(app.waiting_started_at) or ensure_utc(app.arrived_at)
        if treatment_started and waiting_started:
            wait_times_sec.append((treatment_started - waiting_started).total_seconds())

        if app.status in [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]:
            upcoming.append(op_resp)
        elif app.status == AppointmentStatus.ARRIVED:
            arrived.append(op_resp)
        elif app.status == AppointmentStatus.WAITING:
            waiting.append(op_resp)
        elif app.status == AppointmentStatus.IN_TREATMENT:
            in_treatment.append(op_resp)
        elif app.status == AppointmentStatus.COMPLETED:
            completed.append(op_resp)
        elif app.status == AppointmentStatus.NO_SHOW:
            no_show.append(op_resp)
        elif app.status == AppointmentStatus.CANCELLED:
            cancelled.append(op_resp)

    avg_wait_min = 0.0
    if wait_times_sec:
        avg_wait_min = round(sum(wait_times_sec) / len(wait_times_sec) / 60.0, 1)

    summary = OperationsSummaryResponse(
        date=target_date.isoformat(),
        total_today=len(appointments),
        arrived_count=len(arrived),
        waiting_count=len(waiting),
        in_treatment_count=len(in_treatment),
        completed_count=len(completed),
        no_show_count=len(no_show),
        cancelled_count=len(cancelled),
        avg_waiting_time_minutes=avg_wait_min,
    )

    return OperationsBoardResponse(
        summary=summary,
        upcoming=upcoming,
        arrived=arrived,
        waiting=waiting,
        in_treatment=in_treatment,
        completed=completed,
        no_show=no_show,
        cancelled=cancelled,
    )


def get_doctor_today_appointments(db: Session, clinic_id: int, doctor_id: int, target_date: Optional[date] = None) -> DoctorTodayResponse:
    if target_date is None:
        target_date = date.today()

    now_utc = datetime.now(timezone.utc)
    start_of_day = datetime.combine(target_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    end_of_day = datetime.combine(target_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    appointments = db.query(Appointment).options(
        joinedload(Appointment.patient),
        joinedload(Appointment.doctor),
        joinedload(Appointment.service),
        joinedload(Appointment.treatment_room)
    ).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.doctor_id == doctor_id,
        Appointment.start_datetime >= start_of_day,
        Appointment.start_datetime <= end_of_day
    ).order_by(Appointment.start_datetime.asc()).all()

    waiting_list = []
    in_treatment_list = []
    completed_list = []
    next_app = None

    for app in appointments:
        op_resp = to_operational_response(app, now_utc)
        if app.status in [AppointmentStatus.WAITING, AppointmentStatus.ARRIVED]:
            waiting_list.append(op_resp)
        elif app.status == AppointmentStatus.IN_TREATMENT:
            in_treatment_list.append(op_resp)
        elif app.status == AppointmentStatus.COMPLETED:
            completed_list.append(op_resp)
        elif app.status in [AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]:
            if next_app is None:
                next_app = op_resp

    if next_app is None and waiting_list:
        next_app = waiting_list[0]

    return DoctorTodayResponse(
        next_appointment=next_app,
        waiting_patients=waiting_list,
        in_treatment_patients=in_treatment_list,
        completed_patients=completed_list,
        total_today_count=len(appointments)
    )
