from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.sterilization import (
    InstrumentSet,
    InstrumentSetUsage,
    InstrumentSetStatus,
    SterilizationCycle,
    SterilizationCycleItem,
    SterilizationCycleStatus,
)
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.sterilization import (
    InstrumentSetCreateInput,
    InstrumentSetUpdateInput,
    InstrumentSetUsageCreateInput,
    SterilizationCycleCreateInput,
)
from app.services.audit_service import log_audit


# --- INSTRUMENT SETS ---

def list_instrument_sets(
    db: Session,
    clinic_id: int,
    status_filter: Optional[InstrumentSetStatus] = None,
    search: Optional[str] = None,
    is_active: Optional[bool] = True,
) -> List[InstrumentSet]:
    query = db.query(InstrumentSet).filter(InstrumentSet.clinic_id == clinic_id)
    if is_active is not None:
        query = query.filter(InstrumentSet.is_active == is_active)
    if status_filter:
        query = query.filter(InstrumentSet.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                InstrumentSet.name.ilike(term),
                InstrumentSet.code.ilike(term),
                InstrumentSet.set_type.ilike(term),
            )
        )
    return query.order_by(InstrumentSet.code.asc()).all()


def get_instrument_set(db: Session, clinic_id: int, set_id: int) -> InstrumentSet:
    set_obj = (
        db.query(InstrumentSet)
        .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == set_id)
        .first()
    )
    if not set_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alet seti bulunamadı."
        )
    return set_obj


def create_instrument_set(
    db: Session, clinic_id: int, user: User, input_data: InstrumentSetCreateInput
) -> InstrumentSet:
    # Check duplicate code in clinic
    existing = (
        db.query(InstrumentSet)
        .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.code == input_data.code.strip())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{input_data.code}' kodlu başka bir alet seti zaten mevcut.",
        )

    set_obj = InstrumentSet(
        clinic_id=clinic_id,
        name=input_data.name.strip(),
        code=input_data.code.strip(),
        set_type=input_data.set_type.strip() if input_data.set_type else None,
        status=InstrumentSetStatus.AWAITING_STERILIZATION,
        is_active=True,
        notes=input_data.notes,
    )
    db.add(set_obj)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="INSTRUMENT_SET_CREATED",
        entity_type="InstrumentSet",
        entity_id=set_obj.id,
        new_values={"code": set_obj.code, "name": set_obj.name, "status": set_obj.status.value},
    )
    return set_obj


def update_instrument_set(
    db: Session, clinic_id: int, user: User, set_id: int, input_data: InstrumentSetUpdateInput
) -> InstrumentSet:
    set_obj = get_instrument_set(db, clinic_id, set_id)
    old_status = set_obj.status

    if input_data.name is not None:
        set_obj.name = input_data.name.strip()
    if input_data.code is not None:
        set_obj.code = input_data.code.strip()
    if input_data.set_type is not None:
        set_obj.set_type = input_data.set_type.strip() if input_data.set_type else None
    if input_data.is_active is not None:
        set_obj.is_active = input_data.is_active
    if input_data.notes is not None:
        set_obj.notes = input_data.notes

    if input_data.status is not None and input_data.status != old_status:
        # Invariant: IN_USE set cannot jump directly to OUT_OF_SERVICE!
        if old_status == InstrumentSetStatus.IN_USE and input_data.status == InstrumentSetStatus.OUT_OF_SERVICE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Aktif hasta kullanımında olan alet seti servis dışına alınamaz. Önce kullanımı tamamlayın.",
            )
        set_obj.status = input_data.status
        log_audit(
            db=db,
            clinic_id=clinic_id,
            actor_user=user,
            action="INSTRUMENT_SET_STATUS_CHANGED",
            entity_type="InstrumentSet",
            entity_id=set_obj.id,
            old_values={"status": old_status.value},
            new_values={"status": set_obj.status.value},
        )

    db.flush()
    return set_obj


# --- INSTRUMENT USAGE & TRACEABILITY ---

def assign_instrument_set_to_appointment(
    db: Session, clinic_id: int, user: User, input_data: InstrumentSetUsageCreateInput
) -> InstrumentSetUsage:
    # 1. Lock InstrumentSet
    set_obj = (
        db.query(InstrumentSet)
        .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == input_data.instrument_set_id)
        .with_for_update()
        .first()
    )
    if not set_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alet seti bulunamadı.")

    # Rule: Only STERILE_READY sets can be assigned!
    if set_obj.status != InstrumentSetStatus.STERILE_READY:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{set_obj.name}' alet seti steril ve kullanıma hazır durumda değil (Mevcut durum: {set_obj.status.value}).",
        )

    # 2. Validate Appointment & Patient
    appointment = (
        db.query(Appointment)
        .filter(Appointment.id == input_data.appointment_id, Appointment.clinic_id == clinic_id)
        .first()
    )
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı.")

    if appointment.patient_id != input_data.patient_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Randevu ile hasta bilgisi uyuşmuyor.")

    # 3. Check for existing active usage of this set
    active_usage = (
        db.query(InstrumentSetUsage)
        .filter(
            InstrumentSetUsage.clinic_id == clinic_id,
            InstrumentSetUsage.instrument_set_id == set_obj.id,
            InstrumentSetUsage.completed_at == None,
        )
        .first()
    )
    if active_usage:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{set_obj.name}' seti zaten aktif bir randevuda kullanımda.",
        )

    # Update set status
    set_obj.status = InstrumentSetStatus.IN_USE

    usage = InstrumentSetUsage(
        clinic_id=clinic_id,
        instrument_set_id=set_obj.id,
        patient_id=input_data.patient_id,
        appointment_id=input_data.appointment_id,
        procedure_id=input_data.procedure_id,
        used_by_doctor_id=appointment.doctor_id,
        started_at=datetime.now(),
        created_by_user_id=user.id,
    )
    db.add(usage)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="INSTRUMENT_SET_USED",
        entity_type="InstrumentSetUsage",
        entity_id=usage.id,
        new_values={"set_id": set_obj.id, "appointment_id": appointment.id, "patient_id": input_data.patient_id},
    )
    return usage


def complete_instrument_set_usage(
    db: Session, clinic_id: int, user: User, usage_id: int
) -> InstrumentSetUsage:
    usage = (
        db.query(InstrumentSetUsage)
        .filter(InstrumentSetUsage.clinic_id == clinic_id, InstrumentSetUsage.id == usage_id)
        .first()
    )
    if not usage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanım kaydı bulunamadı.")

    if usage.completed_at is not None:
        return usage

    usage.completed_at = datetime.now()

    set_obj = (
        db.query(InstrumentSet)
        .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == usage.instrument_set_id)
        .with_for_update()
        .first()
    )
    if set_obj and set_obj.status == InstrumentSetStatus.IN_USE:
        set_obj.status = InstrumentSetStatus.USED_DIRTY

    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="INSTRUMENT_SET_STATUS_CHANGED",
        entity_type="InstrumentSet",
        entity_id=set_obj.id if set_obj else 0,
        old_values={"status": "IN_USE"},
        new_values={"status": "USED_DIRTY"},
    )
    return usage


def get_appointment_instrument_sets(
    db: Session, clinic_id: int, appointment_id: int
) -> List[InstrumentSetUsage]:
    return (
        db.query(InstrumentSetUsage)
        .filter(
            InstrumentSetUsage.clinic_id == clinic_id,
            InstrumentSetUsage.appointment_id == appointment_id,
        )
        .order_by(InstrumentSetUsage.started_at.asc())
        .all()
    )


# --- STERILIZATION CYCLES ---

def list_sterilization_cycles(
    db: Session, clinic_id: int, status_filter: Optional[SterilizationCycleStatus] = None
) -> List[SterilizationCycle]:
    query = db.query(SterilizationCycle).filter(SterilizationCycle.clinic_id == clinic_id)
    if status_filter:
        query = query.filter(SterilizationCycle.status == status_filter)
    return query.order_by(SterilizationCycle.created_at.desc()).all()


def get_sterilization_cycle(db: Session, clinic_id: int, cycle_id: int) -> SterilizationCycle:
    cycle = (
        db.query(SterilizationCycle)
        .filter(SterilizationCycle.clinic_id == clinic_id, SterilizationCycle.id == cycle_id)
        .first()
    )
    if not cycle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Sterilizasyon döngüsü bulunamadı."
        )
    return cycle


def create_sterilization_cycle(
    db: Session, clinic_id: int, user: User, input_data: SterilizationCycleCreateInput
) -> SterilizationCycle:
    # Code uniqueness check
    existing = (
        db.query(SterilizationCycle)
        .filter(SterilizationCycle.clinic_id == clinic_id, SterilizationCycle.cycle_code == input_data.cycle_code.strip())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{input_data.cycle_code}' kodlu başka bir sterilizasyon döngüsü zaten mevcut.",
        )

    cycle = SterilizationCycle(
        clinic_id=clinic_id,
        cycle_code=input_data.cycle_code.strip(),
        device_name=input_data.device_name.strip() if input_data.device_name else None,
        status=SterilizationCycleStatus.PLANNED,
        created_by_user_id=user.id,
        notes=input_data.notes,
    )
    db.add(cycle)
    db.flush()

    # Add sets if provided
    for set_id in input_data.instrument_set_ids:
        add_set_to_cycle(db, clinic_id, user, cycle.id, set_id)

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STERILIZATION_CYCLE_CREATED",
        entity_type="SterilizationCycle",
        entity_id=cycle.id,
        new_values={"cycle_code": cycle.cycle_code, "status": cycle.status.value},
    )
    return cycle


def add_set_to_cycle(
    db: Session, clinic_id: int, user: User, cycle_id: int, set_id: int
) -> SterilizationCycleItem:
    cycle = get_sterilization_cycle(db, clinic_id, cycle_id)

    # Invariant: Items can ONLY be modified in PLANNED status!
    if cycle.status != SterilizationCycleStatus.PLANNED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Başlatılmış veya tamamlanmış sterilizasyon döngüsüne alet seti eklenemez.",
        )

    set_obj = get_instrument_set(db, clinic_id, set_id)
    if set_obj.status not in (InstrumentSetStatus.USED_DIRTY, InstrumentSetStatus.AWAITING_STERILIZATION):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{set_obj.name}' alet seti kirli veya sterilizasyon bekler durumda değil (Mevcut: {set_obj.status.value}).",
        )

    # Check if already added
    existing_item = (
        db.query(SterilizationCycleItem)
        .filter(
            SterilizationCycleItem.clinic_id == clinic_id,
            SterilizationCycleItem.sterilization_cycle_id == cycle.id,
            SterilizationCycleItem.instrument_set_id == set_obj.id,
        )
        .first()
    )
    if existing_item:
        return existing_item

    item = SterilizationCycleItem(
        clinic_id=clinic_id,
        sterilization_cycle_id=cycle.id,
        instrument_set_id=set_obj.id,
    )
    db.add(item)

    if set_obj.status == InstrumentSetStatus.USED_DIRTY:
        set_obj.status = InstrumentSetStatus.AWAITING_STERILIZATION

    db.flush()
    return item


def remove_set_from_cycle(
    db: Session, clinic_id: int, user: User, cycle_id: int, set_id: int
):
    cycle = get_sterilization_cycle(db, clinic_id, cycle_id)

    # Invariant: Items can ONLY be modified in PLANNED status!
    if cycle.status != SterilizationCycleStatus.PLANNED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Başlatılmış veya tamamlanmış sterilizasyon döngüsünden alet seti çıkarılamaz.",
        )

    item = (
        db.query(SterilizationCycleItem)
        .filter(
            SterilizationCycleItem.clinic_id == clinic_id,
            SterilizationCycleItem.sterilization_cycle_id == cycle.id,
            SterilizationCycleItem.instrument_set_id == set_id,
        )
        .first()
    )
    if item:
        db.delete(item)
        db.flush()


def start_sterilization_cycle(
    db: Session, clinic_id: int, user: User, cycle_id: int
) -> SterilizationCycle:
    cycle = get_sterilization_cycle(db, clinic_id, cycle_id)

    if cycle.status != SterilizationCycleStatus.PLANNED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Döngü başlatılamaz. Mevcut durum: {cycle.status.value}",
        )

    if not cycle.items or len(cycle.items) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Döngüde en az bir alet seti bulunmalıdır.",
        )

    cycle.status = SterilizationCycleStatus.RUNNING
    cycle.started_at = datetime.now()

    for cycle_item in cycle.items:
        set_obj = (
            db.query(InstrumentSet)
            .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == cycle_item.instrument_set_id)
            .with_for_update()
            .first()
        )
        if set_obj:
            set_obj.status = InstrumentSetStatus.STERILIZING

    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STERILIZATION_CYCLE_STARTED",
        entity_type="SterilizationCycle",
        entity_id=cycle.id,
        old_values={"status": "PLANNED"},
        new_values={"status": "RUNNING"},
    )
    return cycle


def complete_sterilization_cycle(
    db: Session, clinic_id: int, user: User, cycle_id: int
) -> SterilizationCycle:
    cycle = get_sterilization_cycle(db, clinic_id, cycle_id)

    if cycle.status != SterilizationCycleStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Sadece çalışmakta olan (RUNNING) döngü başarıyla tamamlanabilir. Mevcut durum: {cycle.status.value}",
        )

    cycle.status = SterilizationCycleStatus.COMPLETED
    cycle.completed_at = datetime.now()
    cycle.verified_by_user_id = user.id

    for cycle_item in cycle.items:
        set_obj = (
            db.query(InstrumentSet)
            .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == cycle_item.instrument_set_id)
            .with_for_update()
            .first()
        )
        if set_obj:
            set_obj.status = InstrumentSetStatus.STERILE_READY

    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STERILIZATION_CYCLE_COMPLETED",
        entity_type="SterilizationCycle",
        entity_id=cycle.id,
        old_values={"status": "RUNNING"},
        new_values={"status": "COMPLETED"},
    )
    return cycle


def fail_sterilization_cycle(
    db: Session, clinic_id: int, user: User, cycle_id: int
) -> SterilizationCycle:
    cycle = get_sterilization_cycle(db, clinic_id, cycle_id)

    if cycle.status not in (SterilizationCycleStatus.RUNNING, SterilizationCycleStatus.PLANNED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Döngü başarısız olarak işaretlenemez. Mevcut durum: {cycle.status.value}",
        )

    old_st = cycle.status
    cycle.status = SterilizationCycleStatus.FAILED
    cycle.completed_at = datetime.now()
    cycle.verified_by_user_id = user.id

    # Rule: Failed cycle sets MUST return to AWAITING_STERILIZATION!
    for cycle_item in cycle.items:
        set_obj = (
            db.query(InstrumentSet)
            .filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.id == cycle_item.instrument_set_id)
            .with_for_update()
            .first()
        )
        if set_obj:
            set_obj.status = InstrumentSetStatus.AWAITING_STERILIZATION

    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STERILIZATION_CYCLE_FAILED",
        entity_type="SterilizationCycle",
        entity_id=cycle.id,
        old_values={"status": old_st.value},
        new_values={"status": "FAILED"},
    )

    # Admin ve Staff kullanıcılarına uygulama içi bildirim gönder
    from app.services import notification_service
    from app.models.notification import NotificationChannel
    from app.models.user import UserRole, User

    admin_users = (
        db.query(User)
        .filter(
            User.clinic_id == clinic_id,
            User.role.in_([UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER]),
            User.is_active == True,
        )
        .all()
    )
    event_key = f"sterilization_cycle:{cycle.id}:failed"
    for admin_u in admin_users:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=clinic_id,
            user_id=admin_u.id,
            title="Sterilizasyon Döngüsü Başarısız",
            body=f"'{cycle.cycle_code}' kodlu sterilizasyon döngüsü başarısız oldu. Alet setleri tekrar yıkamaya ve sterilizasyon beklemeye alındı.",
            event_key=event_key,
            channel=NotificationChannel.IN_APP.value,
        )

    return cycle



def get_sterilization_summary(db: Session, clinic_id: int) -> Dict[str, Any]:
    sets = db.query(InstrumentSet).filter(InstrumentSet.clinic_id == clinic_id, InstrumentSet.is_active == True).all()

    counts = {
        "sterile_ready_count": 0,
        "in_use_count": 0,
        "used_dirty_count": 0,
        "awaiting_sterilization_count": 0,
        "sterilizing_count": 0,
        "out_of_service_count": 0,
    }

    for s in sets:
        if s.status == InstrumentSetStatus.STERILE_READY:
            counts["sterile_ready_count"] += 1
        elif s.status == InstrumentSetStatus.IN_USE:
            counts["in_use_count"] += 1
        elif s.status == InstrumentSetStatus.USED_DIRTY:
            counts["used_dirty_count"] += 1
        elif s.status == InstrumentSetStatus.AWAITING_STERILIZATION:
            counts["awaiting_sterilization_count"] += 1
        elif s.status == InstrumentSetStatus.STERILIZING:
            counts["sterilizing_count"] += 1
        elif s.status == InstrumentSetStatus.OUT_OF_SERVICE:
            counts["out_of_service_count"] += 1

    active_cycles = (
        db.query(SterilizationCycle)
        .filter(
            SterilizationCycle.clinic_id == clinic_id,
            SterilizationCycle.status == SterilizationCycleStatus.RUNNING,
        )
        .count()
    )
    failed_cycles = (
        db.query(SterilizationCycle)
        .filter(
            SterilizationCycle.clinic_id == clinic_id,
            SterilizationCycle.status == SterilizationCycleStatus.FAILED,
        )
        .count()
    )

    counts["active_cycles_count"] = active_cycles
    counts["failed_cycles_count"] = failed_cycles
    return counts
