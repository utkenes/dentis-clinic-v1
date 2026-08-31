from datetime import datetime, date, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.recall_task import ClinicalTask, TaskStatus, PriorityLevel
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.schemas.recall_task import ClinicalTaskCreateInput, ClinicalTaskStatusUpdateInput
from app.services import audit_service, notification_service
from app.models.notification import NotificationChannel


def calculate_task_derived_properties(task: ClinicalTask) -> bool:
    today = date.today()
    if task.due_date and task.due_date < today and task.status in (TaskStatus.OPEN, TaskStatus.IN_PROGRESS):
        return True
    return False


def validate_assigned_user(db: Session, clinic_id: int, assigned_user_id: int) -> User:
    """
    assigned_user_id kullanıcısının aynı klinikte, aktif ve rolünün ADMIN/STAFF/DOCTOR olduğunu doğrular.
    PATIENT kullanıcılara görev atanamaz.
    """
    user = db.query(User).filter(User.id == assigned_user_id, User.clinic_id == clinic_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Atanacak kullanıcı bulunamadı.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pasif durumdaki kullanıcılara görev atanamaz.")

    if user.role == UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Klinik operasyon görevleri hasta (PATIENT) rolündeki kullanıcılara atanamaz.",
        )

    return user


def create_clinical_task(
    db: Session,
    clinic_id: int,
    input_data: ClinicalTaskCreateInput,
    actor_user: User,
) -> ClinicalTask:
    if input_data.assigned_user_id:
        validate_assigned_user(db, clinic_id, input_data.assigned_user_id)

    task = ClinicalTask(
        clinic_id=clinic_id,
        patient_id=input_data.patient_id,
        appointment_id=input_data.appointment_id,
        doctor_id=input_data.doctor_id,
        lab_job_id=input_data.lab_job_id,
        assigned_user_id=input_data.assigned_user_id,
        title=input_data.title,
        description=input_data.description,
        status=TaskStatus.OPEN,
        priority=input_data.priority,
        due_date=input_data.due_date,
        created_by_user_id=actor_user.id,
    )
    db.add(task)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="CLINICAL_TASK_CREATED",
        entity_type="CLINICAL_TASK",
        entity_id=task.id,
        new_values={"title": task.title, "assigned_user_id": task.assigned_user_id},
    )

    if task.assigned_user_id:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=clinic_id,
            user_id=task.assigned_user_id,
            title="Yeni Görev Atandı",
            body=f"'{task.title}' görevi tarafınıza atandı.",
            event_key=f"task:{task.id}:assigned",
            channel=NotificationChannel.IN_APP.value,
        )

    db.commit()
    db.refresh(task)
    return task


def update_clinical_task_status(
    db: Session,
    clinic_id: int,
    task_id: int,
    input_data: ClinicalTaskStatusUpdateInput,
    actor_user: User,
) -> ClinicalTask:
    task = db.query(ClinicalTask).filter(ClinicalTask.id == task_id, ClinicalTask.clinic_id == clinic_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Görev bulunamadı.")

    eski_durum = task.status
    yeni_durum = input_data.status

    if input_data.assigned_user_id is not None:
        validate_assigned_user(db, clinic_id, input_data.assigned_user_id)
        eski_atanan = task.assigned_user_id
        task.assigned_user_id = input_data.assigned_user_id
        if eski_atanan != task.assigned_user_id:
            audit_service.log_audit(
                db=db,
                clinic_id=clinic_id,
                actor_user=actor_user,
                action="CLINICAL_TASK_ASSIGNED",
                entity_type="CLINICAL_TASK",
                entity_id=task.id,
                new_values={"assigned_user_id": task.assigned_user_id},
            )
            notification_service.bildirim_olustur(
                db=db,
                clinic_id=clinic_id,
                user_id=task.assigned_user_id,
                title="Yeni Görev Atandı",
                body=f"'{task.title}' görevi tarafınıza atandı.",
                event_key=f"task:{task.id}:assigned",
                channel=NotificationChannel.IN_APP.value,
            )

    task.status = yeni_durum

    if yeni_durum == TaskStatus.COMPLETED:
        task.completed_at = datetime.now(timezone.utc)

    if input_data.description:
        task.description = f"{task.description or ''}\n[{datetime.now().strftime('%d.%m.%Y %H:%M')}] {input_data.description}".strip()

    db.flush()
    action_name = "CLINICAL_TASK_COMPLETED" if yeni_durum == TaskStatus.COMPLETED else "CLINICAL_TASK_STATUS_CHANGED"
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action=action_name,
        entity_type="CLINICAL_TASK",
        entity_id=task.id,
        old_values={"status": eski_durum.value},
        new_values={"status": yeni_durum.value},
    )
    db.commit()
    db.refresh(task)
    return task


def list_clinical_tasks(
    db: Session,
    clinic_id: int,
    assigned_user_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    status_filter: Optional[TaskStatus] = None,
    open_only: bool = False,
    overdue_only: bool = False,
    high_priority_only: bool = False,
) -> List[ClinicalTask]:
    query = db.query(ClinicalTask).filter(ClinicalTask.clinic_id == clinic_id)

    if assigned_user_id:
        query = query.filter(ClinicalTask.assigned_user_id == assigned_user_id)
    if doctor_id:
        query = query.filter(ClinicalTask.doctor_id == doctor_id)
    if patient_id:
        query = query.filter(ClinicalTask.patient_id == patient_id)
    if status_filter:
        query = query.filter(ClinicalTask.status == status_filter)

    today = date.today()
    if open_only:
        query = query.filter(ClinicalTask.status.in_([TaskStatus.OPEN, TaskStatus.IN_PROGRESS]))
    if overdue_only:
        query = query.filter(ClinicalTask.due_date < today, ClinicalTask.status.in_([TaskStatus.OPEN, TaskStatus.IN_PROGRESS]))
    if high_priority_only:
        query = query.filter(ClinicalTask.priority.in_([PriorityLevel.HIGH, PriorityLevel.URGENT]))

    return query.order_by(ClinicalTask.created_at.desc()).all()
