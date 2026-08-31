from datetime import datetime, date, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.recall_task import Recall, RecallStatus, RecallType
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.recall_task import RecallCreateInput, RecallStatusUpdateInput
from app.services import audit_service
from app.services.doctor_patient_relationship import verify_doctor_patient_relationship


def calculate_recall_derived_properties(recall: Recall) -> bool:
    """
    due_date < today ve status NOT IN (COMPLETED, CANCELLED, SCHEDULED) ise is_overdue True olur.
    """
    today = date.today()
    if recall.due_date < today and recall.status in (RecallStatus.OPEN, RecallStatus.CONTACTED):
        return True
    return False


def create_recall(
    db: Session,
    clinic_id: int,
    input_data: RecallCreateInput,
    actor_user: User,
    doctor: Optional[Doctor] = None,
) -> Recall:
    patient = db.query(Patient).filter(Patient.id == input_data.patient_id, Patient.clinic_id == clinic_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı.")

    if doctor:
        patient = verify_doctor_patient_relationship(db, doctor, input_data.patient_id)

    doc_id = doctor.id if doctor else input_data.doctor_id

    recall = Recall(
        clinic_id=clinic_id,
        patient_id=patient.id,
        doctor_id=doc_id,
        source_appointment_id=input_data.source_appointment_id,
        source_procedure_id=input_data.source_procedure_id,
        recall_type=input_data.recall_type,
        due_date=input_data.due_date,
        status=RecallStatus.OPEN,
        priority=input_data.priority,
        notes=input_data.notes,
        created_by_user_id=actor_user.id,
    )
    db.add(recall)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="RECALL_CREATED",
        entity_type="RECALL",
        entity_id=recall.id,
        new_values={"patient_id": patient.id, "due_date": recall.due_date.isoformat(), "type": recall.recall_type.value},
    )
    db.commit()
    db.refresh(recall)
    return recall


def update_recall_status(
    db: Session,
    clinic_id: int,
    recall_id: int,
    input_data: RecallStatusUpdateInput,
    actor_user: User,
) -> Recall:
    recall = db.query(Recall).filter(Recall.id == recall_id, Recall.clinic_id == clinic_id).first()
    if not recall:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hatırlatma kaydı bulunamadı.")

    eski_durum = recall.status
    yeni_durum = input_data.status

    # Domain Invariant: status == SCHEDULED ise appointment_id zorunludur!
    if yeni_durum == RecallStatus.SCHEDULED:
        target_app_id = input_data.appointment_id or recall.appointment_id
        if not target_app_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Hatırlatma durumunu 'SCHEDULED' yapmak için randevu bağlantısı (appointment_id) zorunludur.",
            )
        # Randevunun varlığını doğrula
        app_exists = db.query(Appointment).filter(Appointment.id == target_app_id, Appointment.clinic_id == clinic_id).first()
        if not app_exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bağlanmak istenen randevu bulunamadı.")
        recall.appointment_id = target_app_id

    recall.status = yeni_durum

    if yeni_durum == RecallStatus.COMPLETED:
        recall.completed_at = datetime.now(timezone.utc)
        recall.completed_by_user_id = actor_user.id

    if input_data.notes:
        recall.notes = f"{recall.notes or ''}\n[{datetime.now().strftime('%d.%m.%Y %H:%M')}] {input_data.notes}".strip()

    db.flush()
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="RECALL_STATUS_CHANGED",
        entity_type="RECALL",
        entity_id=recall.id,
        old_values={"status": eski_durum.value},
        new_values={"status": yeni_durum.value},
    )
    db.commit()
    db.refresh(recall)
    return recall


def list_recalls(
    db: Session,
    clinic_id: int,
    doctor_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    status_filter: Optional[RecallStatus] = None,
    due_today: bool = False,
    overdue_only: bool = False,
    next_7_days: bool = False,
) -> List[Recall]:
    query = db.query(Recall).filter(Recall.clinic_id == clinic_id)

    if doctor_id:
        query = query.filter(Recall.doctor_id == doctor_id)
    if patient_id:
        query = query.filter(Recall.patient_id == patient_id)
    if status_filter:
        query = query.filter(Recall.status == status_filter)

    today = date.today()
    if due_today:
        query = query.filter(Recall.due_date == today)
    elif overdue_only:
        query = query.filter(Recall.due_date < today, Recall.status.in_([RecallStatus.OPEN, RecallStatus.CONTACTED]))
    elif next_7_days:
        from datetime import timedelta
        end_date = today + timedelta(days=7)
        query = query.filter(Recall.due_date >= today, Recall.due_date <= end_date)

    return query.order_by(Recall.due_date.asc()).all()
