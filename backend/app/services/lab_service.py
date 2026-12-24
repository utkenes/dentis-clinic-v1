from datetime import datetime, date, timezone
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc, func
from fastapi import HTTPException, status

from app.models.dental_lab import DentalLab, LabJob, LabJobStatus, LabJobType
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.dental_lab import (
    DentalLabCreateInput,
    DentalLabUpdateInput,
    LabJobCreateInput,
    LabJobUpdateInput,
    LabJobStatusUpdateInput,
    LabJobMetricsResponse,
)
from app.services import audit_service, notification_service
from app.models.notification import NotificationChannel
from app.services.doctor_patient_relationship import verify_doctor_patient_relationship


# --- Dental Labs Directory (ADMIN CRUD) ---

def create_dental_lab(
    db: Session,
    clinic_id: int,
    input_data: DentalLabCreateInput,
    actor_user: User,
) -> DentalLab:
    lab = DentalLab(
        clinic_id=clinic_id,
        name=input_data.name,
        contact_name=input_data.contact_name,
        phone=input_data.phone,
        email=input_data.email,
        address=input_data.address,
        notes=input_data.notes,
        is_active=input_data.is_active if input_data.is_active is not None else True,
    )
    db.add(lab)
    db.flush()
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="LAB_CREATED",
        entity_type="DENTAL_LAB",
        entity_id=lab.id,
        new_values={"name": lab.name},
    )
    db.commit()
    db.refresh(lab)
    return lab


def update_dental_lab(
    db: Session,
    clinic_id: int,
    lab_id: int,
    input_data: DentalLabUpdateInput,
    actor_user: User,
) -> DentalLab:
    lab = db.query(DentalLab).filter(
        DentalLab.id == lab_id,
        DentalLab.clinic_id == clinic_id,
    ).first()

    if not lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratuvar bulunamadı.")

    eski_durum = lab.is_active
    if input_data.name is not None:
        lab.name = input_data.name
    if input_data.contact_name is not None:
        lab.contact_name = input_data.contact_name
    if input_data.phone is not None:
        lab.phone = input_data.phone
    if input_data.email is not None:
        lab.email = input_data.email
    if input_data.address is not None:
        lab.address = input_data.address
    if input_data.notes is not None:
        lab.notes = input_data.notes
    if input_data.is_active is not None:
        lab.is_active = input_data.is_active

    db.flush()
    action = "LAB_DEACTIVATED" if (eski_durum and not lab.is_active) else "LAB_UPDATED"
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action=action,
        entity_type="DENTAL_LAB",
        entity_id=lab.id,
    )
    db.commit()
    db.refresh(lab)
    return lab


def list_dental_labs(
    db: Session,
    clinic_id: int,
    active_only: bool = True,
) -> List[DentalLab]:
    query = db.query(DentalLab).filter(DentalLab.clinic_id == clinic_id)
    if active_only:
        query = query.filter(DentalLab.is_active == True)
    return query.order_by(DentalLab.name.asc()).all()


# --- Lab Job State Machine Helpers ---

VALID_LAB_TRANSITIONS: Dict[LabJobStatus, List[LabJobStatus]] = {
    LabJobStatus.DRAFT: [LabJobStatus.READY_TO_SEND, LabJobStatus.CANCELLED],
    LabJobStatus.READY_TO_SEND: [LabJobStatus.SENT_TO_LAB, LabJobStatus.CANCELLED],
    LabJobStatus.SENT_TO_LAB: [LabJobStatus.IN_PROGRESS, LabJobStatus.RETURNED_TO_CLINIC, LabJobStatus.CANCELLED],
    LabJobStatus.IN_PROGRESS: [LabJobStatus.RETURNED_TO_CLINIC, LabJobStatus.CANCELLED],
    LabJobStatus.RETURNED_TO_CLINIC: [LabJobStatus.QUALITY_CHECK],
    LabJobStatus.QUALITY_CHECK: [LabJobStatus.READY_FOR_PATIENT, LabJobStatus.REWORK_REQUIRED],
    LabJobStatus.REWORK_REQUIRED: [LabJobStatus.SENT_TO_LAB, LabJobStatus.CANCELLED],
    LabJobStatus.READY_FOR_PATIENT: [LabJobStatus.DELIVERED],
    LabJobStatus.DELIVERED: [],
    LabJobStatus.CANCELLED: [],
}


def calculate_lab_job_derived_properties(job: LabJob) -> Tuple[bool, str]:
    """
    is_overdue ve patient_status_text alanlarını dinamik olarak hesaplar.
    OVERDUE bir DB enum değildir; türetilmiş bir durumdur.
    """
    today = date.today()
    terminal_or_returned = {
        LabJobStatus.RETURNED_TO_CLINIC,
        LabJobStatus.QUALITY_CHECK,
        LabJobStatus.READY_FOR_PATIENT,
        LabJobStatus.DELIVERED,
        LabJobStatus.CANCELLED,
    }
    is_overdue = False
    if job.expected_return_date and job.expected_return_date < today and job.status not in terminal_or_returned:
        is_overdue = True

    status_map = {
        LabJobStatus.DRAFT: "Hazırlanıyor",
        LabJobStatus.READY_TO_SEND: "Hazırlanıyor",
        LabJobStatus.SENT_TO_LAB: "Laboratuvarda hazırlanıyor",
        LabJobStatus.IN_PROGRESS: "Laboratuvarda hazırlanıyor",
        LabJobStatus.RETURNED_TO_CLINIC: "Kliniğe ulaştı",
        LabJobStatus.QUALITY_CHECK: "Kliniğe ulaştı",
        LabJobStatus.REWORK_REQUIRED: "Kliniğe ulaştı",
        LabJobStatus.READY_FOR_PATIENT: "Teslim için hazır",
        LabJobStatus.DELIVERED: "Tamamlandı",
        LabJobStatus.CANCELLED: "İptal Edildi",
    }
    patient_status_text = status_map.get(job.status, "İşleniyor")
    return is_overdue, patient_status_text


# --- Lab Job Operations ---

def create_lab_job(
    db: Session,
    doctor: Doctor,
    input_data: LabJobCreateInput,
    actor_user: User,
) -> LabJob:
    patient = verify_doctor_patient_relationship(db, doctor, input_data.patient_id)

    job = LabJob(
        clinic_id=doctor.clinic_id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_id=input_data.appointment_id,
        treatment_plan_id=input_data.treatment_plan_id,
        procedure_id=input_data.procedure_id,
        lab_id=input_data.lab_id,
        job_type=input_data.job_type,
        status=LabJobStatus.DRAFT,
        tooth_numbers=input_data.tooth_numbers,
        material=input_data.material,
        shade=input_data.shade,
        notes=input_data.notes,
        expected_return_date=input_data.expected_return_date,
        created_by_user_id=actor_user.id,
    )
    db.add(job)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="LAB_JOB_CREATED",
        entity_type="LAB_JOB",
        entity_id=job.id,
        new_values={"patient_id": patient.id, "doctor_id": doctor.id, "job_type": job.job_type.value},
    )
    db.commit()
    db.refresh(job)
    return job


def update_draft_lab_job(
    db: Session,
    doctor: Doctor,
    job_id: int,
    input_data: LabJobUpdateInput,
    actor_user: User,
) -> LabJob:
    job = db.query(LabJob).filter(
        LabJob.id == job_id,
        LabJob.clinic_id == doctor.clinic_id,
        LabJob.doctor_id == doctor.id,
    ).first()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratuvar işi bulunamadı.")

    if job.status != LabJobStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Yalnızca DRAFT durumundaki laboratuvar işleri düzenlenebilir (Mevcut durum: {job.status.value}).",
        )

    if input_data.lab_id is not None:
        job.lab_id = input_data.lab_id
    if input_data.job_type is not None:
        job.job_type = input_data.job_type
    if input_data.tooth_numbers is not None:
        job.tooth_numbers = input_data.tooth_numbers
    if input_data.material is not None:
        job.material = input_data.material
    if input_data.shade is not None:
        job.shade = input_data.shade
    if input_data.notes is not None:
        job.notes = input_data.notes
    if input_data.expected_return_date is not None:
        job.expected_return_date = input_data.expected_return_date

    db.flush()
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="LAB_JOB_UPDATED",
        entity_type="LAB_JOB",
        entity_id=job.id,
    )
    db.commit()
    db.refresh(job)
    return job


def update_lab_job_status(
    db: Session,
    clinic_id: int,
    job_id: int,
    input_data: LabJobStatusUpdateInput,
    actor_user: User,
    doctor: Optional[Doctor] = None,
) -> LabJob:
    """
    Laboratuvar işinin durumunu sunucu taraflı state machine kurallarıyla günceller.
    """
    query = db.query(LabJob).filter(LabJob.id == job_id, LabJob.clinic_id == clinic_id)
    if doctor and actor_user.role == UserRole.DOCTOR:
        query = query.filter(LabJob.doctor_id == doctor.id)

    job = query.first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratuvar işi bulunamadı veya erişim yetkiniz yok.")

    current_st = job.status
    target_st = input_data.status

    if target_st != current_st:
        valid_next = VALID_LAB_TRANSITIONS.get(current_st, [])
        if target_st not in valid_next:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Geçersiz durum geçişi: '{current_st.value}' durumundan '{target_st.value}' durumuna geçilemez.",
            )

        job.status = target_st
        now = datetime.now(timezone.utc)

        if target_st == LabJobStatus.SENT_TO_LAB:
            job.sent_at = now
        elif target_st == LabJobStatus.RETURNED_TO_CLINIC:
            job.returned_at = now
        elif target_st == LabJobStatus.DELIVERED:
            job.delivered_at = now

    if input_data.notes:
        job.notes = f"{job.notes or ''}\n[{datetime.now().strftime('%d.%m.%Y %H:%M')}] {input_data.notes}".strip()

    db.flush()
    action_name = "LAB_JOB_CANCELLED" if target_st == LabJobStatus.CANCELLED else "LAB_JOB_STATUS_CHANGED"
    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action=action_name,
        entity_type="LAB_JOB",
        entity_id=job.id,
        old_values={"status": current_st.value},
        new_values={"status": target_st.value},
    )

    # READY_FOR_PATIENT durumunda in-app bildirim gönder (hasta ve ilgili doktere)
    if target_st == LabJobStatus.READY_FOR_PATIENT:
        patient = db.query(Patient).filter(Patient.id == job.patient_id).first()
        if patient and patient.user_id:
            notification_service.bildirim_olustur(
                db=db,
                clinic_id=clinic_id,
                user_id=patient.user_id,
                title="Laboratuvar İşiniz Hazır",
                body="Dental protez/işleminiz kliniğimize ulaştı ve teslimat için hazır.",
                event_key=f"lab_job:{job.id}:ready_for_patient",
                channel=NotificationChannel.IN_APP.value,
            )

        doc = db.query(Doctor).filter(Doctor.id == job.doctor_id).first()
        if doc and doc.user_id:
            notification_service.bildirim_olustur(
                db=db,
                clinic_id=clinic_id,
                user_id=doc.user_id,
                title="Laboratuvar İşi Hazır",
                body=f"'{job.job_type.value}' laboratuvar işi kliniğe teslim edildi ve hasta için hazır.",
                event_key=f"lab_job:{job.id}:ready_for_patient_doc",
                channel=NotificationChannel.IN_APP.value,
            )

    db.commit()

    db.refresh(job)
    return job


def get_lab_jobs_list(
    db: Session,
    clinic_id: int,
    doctor_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    status_filter: Optional[LabJobStatus] = None,
    overdue_only: bool = False,
) -> List[LabJob]:
    query = db.query(LabJob).filter(LabJob.clinic_id == clinic_id)

    if doctor_id:
        query = query.filter(LabJob.doctor_id == doctor_id)
    if patient_id:
        query = query.filter(LabJob.patient_id == patient_id)
    if status_filter:
        query = query.filter(LabJob.status == status_filter)

    today = date.today()
    if overdue_only:
        terminal_or_returned = [
            LabJobStatus.RETURNED_TO_CLINIC,
            LabJobStatus.QUALITY_CHECK,
            LabJobStatus.READY_FOR_PATIENT,
            LabJobStatus.DELIVERED,
            LabJobStatus.CANCELLED,
        ]
        query = query.filter(
            LabJob.expected_return_date < today,
            LabJob.status.notin_(terminal_or_returned),
        )

    return query.order_by(LabJob.created_at.desc()).all()


def get_lab_job_metrics(
    db: Session,
    clinic_id: int,
    doctor_id: Optional[int] = None,
) -> LabJobMetricsResponse:
    query = db.query(LabJob).filter(LabJob.clinic_id == clinic_id)
    if doctor_id:
        query = query.filter(LabJob.doctor_id == doctor_id)

    jobs = query.all()
    today = date.today()
    metrics = LabJobMetricsResponse(total_count=len(jobs))

    for j in jobs:
        is_overdue, _ = calculate_lab_job_derived_properties(j)
        if is_overdue:
            metrics.overdue_count += 1

        if j.status in (LabJobStatus.DRAFT, LabJobStatus.READY_TO_SEND):
            metrics.pending_count += 1
        elif j.status in (LabJobStatus.SENT_TO_LAB, LabJobStatus.IN_PROGRESS):
            metrics.in_progress_count += 1
        elif j.status == LabJobStatus.REWORK_REQUIRED:
            metrics.rework_count += 1
        elif j.status == LabJobStatus.READY_FOR_PATIENT:
            metrics.ready_for_patient_count += 1

        if j.returned_at and j.returned_at.date() == today:
            metrics.returned_today_count += 1
        if j.expected_return_date == today:
            metrics.due_today_count += 1

    return metrics
