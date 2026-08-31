from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.instruction import PostTreatmentInstructionTemplate, PatientInstruction
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.instruction import (
    InstructionTemplateCreateInput,
    InstructionTemplateUpdateInput,
    PatientInstructionCreateInput,
)
from app.services import audit_service, notification_service
from app.models.notification import NotificationChannel
from app.services.doctor_patient_relationship import verify_doctor_patient_relationship


# --- Instruction Templates (ADMIN Management) ---

def create_instruction_template(
    db: Session,
    clinic_id: int,
    input_data: InstructionTemplateCreateInput,
    actor_user: User,
) -> PostTreatmentInstructionTemplate:
    template = PostTreatmentInstructionTemplate(
        clinic_id=clinic_id,
        title=input_data.title,
        procedure_type=input_data.procedure_type,
        content=input_data.content,
        is_active=input_data.is_active if input_data.is_active is not None else True,
        created_by_user_id=actor_user.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


def update_instruction_template(
    db: Session,
    clinic_id: int,
    template_id: int,
    input_data: InstructionTemplateUpdateInput,
    actor_user: User,
) -> PostTreatmentInstructionTemplate:
    tmpl = db.query(PostTreatmentInstructionTemplate).filter(
        PostTreatmentInstructionTemplate.id == template_id,
        PostTreatmentInstructionTemplate.clinic_id == clinic_id,
    ).first()

    if not tmpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Şablon bulunamadı.")

    if input_data.title is not None:
        tmpl.title = input_data.title
    if input_data.procedure_type is not None:
        tmpl.procedure_type = input_data.procedure_type
    if input_data.content is not None:
        tmpl.content = input_data.content
    if input_data.is_active is not None:
        tmpl.is_active = input_data.is_active

    db.commit()
    db.refresh(tmpl)
    return tmpl


def delete_instruction_template(
    db: Session,
    clinic_id: int,
    template_id: int,
) -> None:
    tmpl = db.query(PostTreatmentInstructionTemplate).filter(
        PostTreatmentInstructionTemplate.id == template_id,
        PostTreatmentInstructionTemplate.clinic_id == clinic_id,
    ).first()

    if not tmpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Şablon bulunamadı.")

    tmpl.is_active = False
    db.commit()


def list_instruction_templates(
    db: Session,
    clinic_id: int,
    active_only: bool = True,
) -> List[PostTreatmentInstructionTemplate]:
    query = db.query(PostTreatmentInstructionTemplate).filter(
        PostTreatmentInstructionTemplate.clinic_id == clinic_id
    )
    if active_only:
        query = query.filter(PostTreatmentInstructionTemplate.is_active == True)
    return query.order_by(PostTreatmentInstructionTemplate.title.asc()).all()


# --- Patient Care Instructions (DOCTOR Issuance) ---

def issue_patient_instruction(
    db: Session,
    doctor: Doctor,
    patient_id: int,
    input_data: PatientInstructionCreateInput,
    actor_user: User,
) -> PatientInstruction:
    """
    Doktor hastaya tedavi sonrası bakım talimatı tanımlar.
    Metin içerik snapshot olarak saklanır (şablon ileride değişse bile eski talimat bozulmaz).
    """
    patient = verify_doctor_patient_relationship(db, doctor, patient_id)

    instruction = PatientInstruction(
        clinic_id=doctor.clinic_id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_id=input_data.appointment_id,
        procedure_id=input_data.procedure_id,
        template_id=input_data.template_id,
        title=input_data.title,
        content_snapshot=input_data.content_snapshot,
        issued_at=datetime.now(timezone.utc),
        created_by_user_id=actor_user.id,
    )
    db.add(instruction)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="PATIENT_INSTRUCTION_ISSUED",
        entity_type="PATIENT_INSTRUCTION",
        entity_id=instruction.id,
        new_values={"patient_id": patient.id, "doctor_id": doctor.id, "title": instruction.title},
    )

    # In-app bildirim gönder
    if patient.user_id:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=instruction.clinic_id,
            user_id=patient.user_id,
            title="Yeni Bakım ve Kullanım Talimatı",
            body=f"Dr. {doctor.first_name} {doctor.last_name} tarafından '{instruction.title}' talimatı tanımlandı.",
            event_key=f"patient_instruction:{instruction.id}:issued",
            channel=NotificationChannel.IN_APP.value,
        )

    db.commit()
    db.refresh(instruction)
    return instruction


def get_patient_instructions(
    db: Session,
    clinic_id: int,
    patient_id: int,
) -> List[PatientInstruction]:
    """
    Hastaya verilmiş tüm bakım talimatlarını getirir.
    """
    return (
        db.query(PatientInstruction)
        .filter(
            PatientInstruction.patient_id == patient_id,
            PatientInstruction.clinic_id == clinic_id,
        )
        .order_by(PatientInstruction.issued_at.desc())
        .all()
    )
