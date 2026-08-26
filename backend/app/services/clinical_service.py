from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.patient import Patient
from app.models.user import User
from app.models.clinical import (
    ClinicalRecord,
    ToothFinding,
    TreatmentPlan,
    TreatmentPlanItem,
    ClinicalProcedure,
    ClinicalNote,
)
from app.schemas.clinical import (
    ToothFindingCreate,
    ToothFindingUpdate,
    TreatmentPlanCreate,
    TreatmentPlanUpdate,
    TreatmentPlanItemCreate,
    TreatmentPlanItemUpdate,
    TreatmentPlanItemStatus,
    ClinicalProcedureCreate,
    ClinicalNoteCreate,
    ClinicalNoteUpdate,
    ClinicalHistoryItem,
    ClinicalHistoryResponse,
)
from app.services.audit_service import log_audit


VALID_ITEM_TRANSITIONS: Dict[str, List[str]] = {
    "PLANNED": ["APPROVED", "CANCELLED", "COMPLETED"],  # COMPLETED allowed if linked procedure recorded or directly set
    "APPROVED": ["IN_PROGRESS", "CANCELLED", "COMPLETED"],
    "IN_PROGRESS": ["COMPLETED", "CANCELLED"],
    "COMPLETED": [],
    "CANCELLED": [],
}


def get_or_create_clinical_record(db: Session, clinic_id: int, patient_id: int) -> ClinicalRecord:
    """
    Retrieves or lazily initializes the single ClinicalRecord for (clinic_id, patient_id).
    Validates patient exists and belongs to clinic_id.
    """
    hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == clinic_id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı veya bu kliniğe ait değil.",
        )

    record = db.query(ClinicalRecord).filter(
        ClinicalRecord.clinic_id == clinic_id,
        ClinicalRecord.patient_id == patient_id,
    ).first()

    if not record:
        record = ClinicalRecord(
            clinic_id=clinic_id,
            patient_id=patient_id,
        )
        db.add(record)
        db.flush()
        log_audit(
            db=db,
            clinic_id=clinic_id,
            actor_user=None,
            action="clinical_record.created",
            entity_type="ClinicalRecord",
            entity_id=record.id,
            new_values={"patient_id": patient_id},
        )

    return record


# --- ODONTOGRAM / TOOTH FINDINGS ---

def get_odontogram_findings(db: Session, clinic_id: int, patient_id: int) -> List[ToothFinding]:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    return db.query(ToothFinding).filter(
        ToothFinding.clinical_record_id == record.id,
        ToothFinding.clinic_id == clinic_id,
    ).order_by(ToothFinding.tooth_number.asc()).all()


def create_tooth_finding(
    db: Session,
    clinic_id: int,
    patient_id: int,
    finding_in: ToothFindingCreate,
    actor_user: User,
) -> ToothFinding:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)

    finding = ToothFinding(
        clinic_id=clinic_id,
        patient_id=patient_id,
        clinical_record_id=record.id,
        tooth_number=finding_in.tooth_number,
        finding_type=finding_in.finding_type.value,
        surface=finding_in.surface.value if finding_in.surface else None,
        notes=finding_in.notes,
        status="ACTIVE",
        created_by_user_id=actor_user.id,
    )
    db.add(finding)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="odontogram.finding.created",
        entity_type="ToothFinding",
        entity_id=finding.id,
        new_values={
            "patient_id": patient_id,
            "tooth_number": finding.tooth_number,
            "finding_type": finding.finding_type,
            "surface": finding.surface,
        },
    )
    db.commit()
    db.refresh(finding)
    return finding


def update_tooth_finding(
    db: Session,
    clinic_id: int,
    patient_id: int,
    finding_id: int,
    finding_in: ToothFindingUpdate,
    actor_user: User,
) -> ToothFinding:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    finding = db.query(ToothFinding).filter(
        ToothFinding.id == finding_id,
        ToothFinding.clinical_record_id == record.id,
        ToothFinding.clinic_id == clinic_id,
    ).first()
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulgu bulunamadı.",
        )

    old_values = {
        "finding_type": finding.finding_type,
        "surface": finding.surface,
        "notes": finding.notes,
        "status": finding.status,
    }

    if finding_in.finding_type is not None:
        finding.finding_type = finding_in.finding_type.value
    if finding_in.surface is not None:
        finding.surface = finding_in.surface.value
    if finding_in.notes is not None:
        finding.notes = finding_in.notes
    if finding_in.status is not None:
        finding.status = finding_in.status

    db.flush()
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="odontogram.finding.updated",
        entity_type="ToothFinding",
        entity_id=finding.id,
        old_values=old_values,
        new_values={
            "finding_type": finding.finding_type,
            "surface": finding.surface,
            "notes": finding.notes,
            "status": finding.status,
        },
    )
    db.commit()
    db.refresh(finding)
    return finding


def delete_tooth_finding(
    db: Session,
    clinic_id: int,
    patient_id: int,
    finding_id: int,
    actor_user: User,
) -> None:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    finding = db.query(ToothFinding).filter(
        ToothFinding.id == finding_id,
        ToothFinding.clinical_record_id == record.id,
        ToothFinding.clinic_id == clinic_id,
    ).first()
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulgu bulunamadı.",
        )

    old_values = {
        "tooth_number": finding.tooth_number,
        "finding_type": finding.finding_type,
    }

    db.delete(finding)
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="odontogram.finding.deleted",
        entity_type="ToothFinding",
        entity_id=finding_id,
        old_values=old_values,
    )
    db.commit()


# --- TREATMENT PLANS & ITEMS ---

def get_treatment_plans(db: Session, clinic_id: int, patient_id: int) -> List[TreatmentPlan]:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    return db.query(TreatmentPlan).filter(
        TreatmentPlan.clinical_record_id == record.id,
        TreatmentPlan.clinic_id == clinic_id,
    ).order_by(TreatmentPlan.created_at.desc()).all()


def get_treatment_plan_by_id(db: Session, clinic_id: int, patient_id: int, plan_id: int) -> TreatmentPlan:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    plan = db.query(TreatmentPlan).filter(
        TreatmentPlan.id == plan_id,
        TreatmentPlan.clinical_record_id == record.id,
        TreatmentPlan.clinic_id == clinic_id,
    ).first()
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tedavi planı bulunamadı.",
        )
    return plan


def create_treatment_plan(
    db: Session,
    clinic_id: int,
    patient_id: int,
    plan_in: TreatmentPlanCreate,
    actor_user: User,
) -> TreatmentPlan:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)

    plan = TreatmentPlan(
        clinic_id=clinic_id,
        patient_id=patient_id,
        clinical_record_id=record.id,
        title=plan_in.title,
        description=plan_in.description,
        status="DRAFT",
        created_by_user_id=actor_user.id,
    )
    db.add(plan)
    db.flush()

    if plan_in.items:
        for idx, item_data in enumerate(plan_in.items, start=1):
            item = TreatmentPlanItem(
                clinic_id=clinic_id,
                treatment_plan_id=plan.id,
                tooth_number=item_data.tooth_number,
                service_id=item_data.service_id,
                procedure_name=item_data.procedure_name,
                description=item_data.description,
                status="PLANNED",
                estimated_cost=float(item_data.estimated_cost) if item_data.estimated_cost is not None else None,
                sequence_order=item_data.sequence_order or idx,
            )
            db.add(item)

    db.flush()
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="treatment_plan.created",
        entity_type="TreatmentPlan",
        entity_id=plan.id,
        new_values={
            "title": plan.title,
            "patient_id": patient_id,
            "status": plan.status,
        },
    )
    db.commit()
    db.refresh(plan)
    return plan


def update_treatment_plan(
    db: Session,
    clinic_id: int,
    patient_id: int,
    plan_id: int,
    plan_in: TreatmentPlanUpdate,
    actor_user: User,
) -> TreatmentPlan:
    plan = get_treatment_plan_by_id(db, clinic_id, patient_id, plan_id)

    old_values = {
        "title": plan.title,
        "description": plan.description,
        "status": plan.status,
    }

    if plan_in.title is not None:
        plan.title = plan_in.title
    if plan_in.description is not None:
        plan.description = plan_in.description
    if plan_in.status is not None:
        plan.status = plan_in.status.value

    db.flush()
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="treatment_plan.updated" if plan_in.status is None else "treatment_plan.status_changed",
        entity_type="TreatmentPlan",
        entity_id=plan.id,
        old_values=old_values,
        new_values={
            "title": plan.title,
            "description": plan.description,
            "status": plan.status,
        },
    )
    db.commit()
    db.refresh(plan)
    return plan


def add_treatment_plan_item(
    db: Session,
    clinic_id: int,
    patient_id: int,
    plan_id: int,
    item_in: TreatmentPlanItemCreate,
    actor_user: User,
) -> TreatmentPlanItem:
    plan = get_treatment_plan_by_id(db, clinic_id, patient_id, plan_id)

    item = TreatmentPlanItem(
        clinic_id=clinic_id,
        treatment_plan_id=plan.id,
        tooth_number=item_in.tooth_number,
        service_id=item_in.service_id,
        procedure_name=item_in.procedure_name,
        description=item_in.description,
        status="PLANNED",
        estimated_cost=float(item_in.estimated_cost) if item_in.estimated_cost is not None else None,
        sequence_order=item_in.sequence_order,
    )
    db.add(item)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="treatment_plan_item.created",
        entity_type="TreatmentPlanItem",
        entity_id=item.id,
        new_values={
            "treatment_plan_id": plan_id,
            "procedure_name": item.procedure_name,
            "status": item.status,
        },
    )
    db.commit()
    db.refresh(item)
    return item


def update_treatment_plan_item(
    db: Session,
    clinic_id: int,
    patient_id: int,
    plan_id: int,
    item_id: int,
    item_in: TreatmentPlanItemUpdate,
    actor_user: User,
) -> TreatmentPlanItem:
    plan = get_treatment_plan_by_id(db, clinic_id, patient_id, plan_id)
    item = db.query(TreatmentPlanItem).filter(
        TreatmentPlanItem.id == item_id,
        TreatmentPlanItem.treatment_plan_id == plan.id,
        TreatmentPlanItem.clinic_id == clinic_id,
    ).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tedavi kalemi bulunamadı.",
        )

    old_values = {
        "procedure_name": item.procedure_name,
        "status": item.status,
        "estimated_cost": float(item.estimated_cost) if item.estimated_cost is not None else None,
    }

    # Status transition check
    if item_in.status is not None and item_in.status.value != item.status:
        new_status = item_in.status.value
        allowed_next = VALID_ITEM_TRANSITIONS.get(item.status, [])
        if new_status not in allowed_next:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Geçersiz durum geçişi: '{item.status}' durumundaki işlem '{new_status}' durumuna geçirilemez.",
            )

        # RULE 1 ENFORCEMENT:
        # Transitioning to COMPLETED directly updates only item.status.
        # It does NOT create a ClinicalProcedure record automatically!
        item.status = new_status

    if item_in.tooth_number is not None:
        item.tooth_number = item_in.tooth_number
    if item_in.service_id is not None:
        item.service_id = item_in.service_id
    if item_in.procedure_name is not None:
        item.procedure_name = item_in.procedure_name
    if item_in.description is not None:
        item.description = item_in.description
    if item_in.estimated_cost is not None:
        item.estimated_cost = float(item_in.estimated_cost)
    if item_in.sequence_order is not None:
        item.sequence_order = item_in.sequence_order

    db.flush()
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="treatment_plan_item.status_changed" if item_in.status is not None else "treatment_plan_item.updated",
        entity_type="TreatmentPlanItem",
        entity_id=item.id,
        old_values=old_values,
        new_values={
            "procedure_name": item.procedure_name,
            "status": item.status,
            "estimated_cost": float(item.estimated_cost) if item.estimated_cost is not None else None,
        },
    )
    db.commit()
    db.refresh(item)
    return item


def delete_treatment_plan_item(
    db: Session,
    clinic_id: int,
    patient_id: int,
    plan_id: int,
    item_id: int,
    actor_user: User,
) -> None:
    """
    RULE 2 ENFORCEMENT:
    Protects treatment plan item history from destructive deletion.
    - Item must be in PLANNED status.
    - Item must NOT be referenced by any ClinicalProcedure.
    Otherwise returns 400 Bad Request.
    """
    plan = get_treatment_plan_by_id(db, clinic_id, patient_id, plan_id)
    item = db.query(TreatmentPlanItem).filter(
        TreatmentPlanItem.id == item_id,
        TreatmentPlanItem.treatment_plan_id == plan.id,
        TreatmentPlanItem.clinic_id == clinic_id,
    ).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tedavi kalemi bulunamadı.",
        )

    if item.status != "PLANNED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Silinemez: Yalnızca PLANNED durumundaki tedavi kalemleri silinebilir (Mevcut durum: '{item.status}'). İptal etmek için durumunu CANCELLED olarak güncelleyiniz.",
        )

    # Check if referenced by clinical procedure history
    ref_procedure = db.query(ClinicalProcedure).filter(ClinicalProcedure.treatment_plan_item_id == item.id).first()
    if ref_procedure:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Silinemez: Bu tedavi kalemi yapılmış klinik işlemler geçmişinde referans gösterilmektedir.",
        )

    old_values = {
        "procedure_name": item.procedure_name,
        "status": item.status,
    }
    db.delete(item)
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="treatment_plan_item.deleted",
        entity_type="TreatmentPlanItem",
        entity_id=item_id,
        old_values=old_values,
    )
    db.commit()


# --- CLINICAL PROCEDURES ---

def get_clinical_procedures(db: Session, clinic_id: int, patient_id: int) -> List[ClinicalProcedure]:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    return db.query(ClinicalProcedure).filter(
        ClinicalProcedure.clinical_record_id == record.id,
        ClinicalProcedure.clinic_id == clinic_id,
    ).order_by(ClinicalProcedure.performed_at.desc()).all()


def record_clinical_procedure(
    db: Session,
    clinic_id: int,
    patient_id: int,
    procedure_in: ClinicalProcedureCreate,
    actor_user: User,
) -> ClinicalProcedure:
    """
    Records an explicit performed clinical procedure (historical clinical fact).
    If procedure_in.treatment_plan_item_id is provided, transactionally advances
    that linked item status to COMPLETED if valid.
    """
    record = get_or_create_clinical_record(db, clinic_id, patient_id)

    performed_time = procedure_in.performed_at or datetime.now(timezone.utc)

    # If linked to a treatment plan item, update plan item status to COMPLETED if allowed
    if procedure_in.treatment_plan_item_id:
        plan_item = db.query(TreatmentPlanItem).filter(
            TreatmentPlanItem.id == procedure_in.treatment_plan_item_id,
            TreatmentPlanItem.clinic_id == clinic_id,
        ).first()
        if plan_item:
            if plan_item.status in ["PLANNED", "APPROVED", "IN_PROGRESS"]:
                plan_item.status = "COMPLETED"
                log_audit(
                    db=db,
                    clinic_id=clinic_id,
                    actor_user=actor_user,
                    action="treatment_plan_item.status_changed",
                    entity_type="TreatmentPlanItem",
                    entity_id=plan_item.id,
                    new_values={"status": "COMPLETED", "reason": "Linked procedure recorded"},
                )

    procedure = ClinicalProcedure(
        clinic_id=clinic_id,
        patient_id=patient_id,
        clinical_record_id=record.id,
        treatment_plan_item_id=procedure_in.treatment_plan_item_id,
        appointment_id=procedure_in.appointment_id,
        doctor_id=procedure_in.doctor_id,
        tooth_number=procedure_in.tooth_number,
        service_id=procedure_in.service_id,
        procedure_name=procedure_in.procedure_name,
        notes=procedure_in.notes,
        performed_at=performed_time,
        performed_by_user_id=actor_user.id,
    )
    db.add(procedure)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="clinical_procedure.created",
        entity_type="ClinicalProcedure",
        entity_id=procedure.id,
        new_values={
            "procedure_name": procedure.procedure_name,
            "tooth_number": procedure.tooth_number,
            "performed_at": str(procedure.performed_at),
        },
    )
    db.commit()
    db.refresh(procedure)
    return procedure


# --- CLINICAL NOTES ---

def get_clinical_notes(db: Session, clinic_id: int, patient_id: int) -> List[ClinicalNote]:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    return db.query(ClinicalNote).filter(
        ClinicalNote.clinical_record_id == record.id,
        ClinicalNote.clinic_id == clinic_id,
    ).order_by(ClinicalNote.created_at.desc()).all()


def create_clinical_note(
    db: Session,
    clinic_id: int,
    patient_id: int,
    note_in: ClinicalNoteCreate,
    actor_user: User,
) -> ClinicalNote:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)

    note = ClinicalNote(
        clinic_id=clinic_id,
        patient_id=patient_id,
        clinical_record_id=record.id,
        author_user_id=actor_user.id,
        note_type=note_in.note_type.value,
        content=note_in.content,
    )
    db.add(note)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="clinical_note.created",
        entity_type="ClinicalNote",
        entity_id=note.id,
        new_values={
            "note_type": note.note_type,
            "patient_id": patient_id,
        },
    )
    db.commit()
    db.refresh(note)
    return note


def update_clinical_note(
    db: Session,
    clinic_id: int,
    patient_id: int,
    note_id: int,
    note_in: ClinicalNoteUpdate,
    actor_user: User,
) -> ClinicalNote:
    record = get_or_create_clinical_record(db, clinic_id, patient_id)
    note = db.query(ClinicalNote).filter(
        ClinicalNote.id == note_id,
        ClinicalNote.clinical_record_id == record.id,
        ClinicalNote.clinic_id == clinic_id,
    ).first()
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klinik not bulunamadı.",
        )

    old_values = {
        "note_type": note.note_type,
        "content": note.content,
    }

    if note_in.note_type is not None:
        note.note_type = note_in.note_type.value
    if note_in.content is not None:
        note.content = note_in.content

    db.flush()
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="clinical_note.updated",
        entity_type="ClinicalNote",
        entity_id=note.id,
        old_values=old_values,
        new_values={
            "note_type": note.note_type,
            "content": note.content,
        },
    )
    db.commit()
    db.refresh(note)
    return note


# --- CLINICAL HISTORY TIMELINE ---

def _user_actor_name(user: Optional[User]) -> Optional[str]:
    if not user:
        return None
    if user.patient_profile:
        return f"{user.patient_profile.first_name} {user.patient_profile.last_name}"
    return user.email


def get_clinical_history(db: Session, clinic_id: int, patient_id: int) -> ClinicalHistoryResponse:
    """
    Aggregates findings, treatment plan events, performed procedures, and clinical notes
    into a unified, deterministically sorted (newest-first) event timeline.
    """
    record = get_or_create_clinical_record(db, clinic_id, patient_id)

    timeline_items: List[ClinicalHistoryItem] = []

    # 1. Procedures
    procedures = db.query(ClinicalProcedure).filter(
        ClinicalProcedure.clinical_record_id == record.id,
        ClinicalProcedure.clinic_id == clinic_id,
    ).all()
    for proc in procedures:
        performed_user = db.query(User).filter(User.id == proc.performed_by_user_id).first()
        actor_name = _user_actor_name(performed_user)
        timeline_items.append(
            ClinicalHistoryItem(
                id=f"procedure-{proc.id}",
                type="procedure",
                date=proc.performed_at,
                title=f"Yapılan İşlem: {proc.procedure_name}",
                description=proc.notes,
                tooth_number=proc.tooth_number,
                actor_name=actor_name,
                metadata={"procedure_id": proc.id, "treatment_plan_item_id": proc.treatment_plan_item_id},
            )
        )

    # 2. Tooth Findings
    findings = db.query(ToothFinding).filter(
        ToothFinding.clinical_record_id == record.id,
        ToothFinding.clinic_id == clinic_id,
    ).all()
    for find in findings:
        created_user = db.query(User).filter(User.id == find.created_by_user_id).first()
        actor_name = _user_actor_name(created_user)
        surface_str = f" ({find.surface})" if find.surface else ""
        timeline_items.append(
            ClinicalHistoryItem(
                id=f"finding-{find.id}",
                type="finding",
                date=find.created_at,
                title=f"Diş #{find.tooth_number}{surface_str} Bulgusu: {find.finding_type.upper()}",
                description=find.notes,
                tooth_number=find.tooth_number,
                actor_name=actor_name,
                metadata={"finding_type": find.finding_type, "surface": find.surface, "status": find.status},
            )
        )

    # 3. Treatment Plans
    plans = db.query(TreatmentPlan).filter(
        TreatmentPlan.clinical_record_id == record.id,
        TreatmentPlan.clinic_id == clinic_id,
    ).all()
    for plan in plans:
        created_user = db.query(User).filter(User.id == plan.created_by_user_id).first()
        actor_name = _user_actor_name(created_user)
        timeline_items.append(
            ClinicalHistoryItem(
                id=f"plan-{plan.id}",
                type="treatment_plan",
                date=plan.created_at,
                title=f"Tedavi Planı Oluşturuldu: {plan.title}",
                description=plan.description,
                actor_name=actor_name,
                metadata={"status": plan.status, "item_count": len(plan.items)},
            )
        )

    # 4. Clinical Notes
    notes = db.query(ClinicalNote).filter(
        ClinicalNote.clinical_record_id == record.id,
        ClinicalNote.clinic_id == clinic_id,
    ).all()
    for note in notes:
        author_user = db.query(User).filter(User.id == note.author_user_id).first()
        actor_name = _user_actor_name(author_user)
        timeline_items.append(
            ClinicalHistoryItem(
                id=f"note-{note.id}",
                type="note",
                date=note.created_at,
                title=f"Klinik Not ({note.note_type})",
                description=note.content,
                actor_name=actor_name,
                metadata={"note_type": note.note_type},
            )
        )

    # Sort descending by date
    timeline_items.sort(key=lambda x: x.date, reverse=True)
    return ClinicalHistoryResponse(items=timeline_items)
