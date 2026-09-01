from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.clinical import ClinicalNote, ClinicalNoteAmendment, ClinicalRecord
from app.models.user import User
from app.schemas.clinical import ClinicalNoteResponse, ClinicalNoteAmendmentResponse
from app.services import audit_service


def create_clinical_note(
    db: Session,
    clinic_id: int,
    patient_id: int,
    clinical_record_id: int,
    author_user: User,
    note_type: str,
    content: str,
) -> ClinicalNote:
    """
    Creates a new draft clinical note.
    """
    note = ClinicalNote(
        clinic_id=clinic_id,
        patient_id=patient_id,
        clinical_record_id=clinical_record_id,
        author_user_id=author_user.id,
        note_type=note_type,
        content=content.strip(),
        is_finalized=False,
    )
    db.add(note)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=author_user,
        action="CLINICAL_NOTE_CREATED",
        entity_type="clinical_note",
        entity_id=note.id,
        new_values={"note_type": note_type, "content": content}
    )

    db.commit()
    db.refresh(note)
    return note


def update_clinical_note(
    db: Session,
    clinic_id: int,
    note_id: int,
    author_user: User,
    note_type: Optional[str] = None,
    content: Optional[str] = None,
) -> ClinicalNote:
    """
    Updates a DRAFT clinical note.
    Prevents direct modification of FINALIZED notes (returns 409 Conflict).
    """
    note = db.query(ClinicalNote).filter(
        ClinicalNote.id == note_id,
        ClinicalNote.clinic_id == clinic_id
    ).with_for_update().first()

    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klinik not bulunamadı.")

    if note.is_finalized:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="FINALIZED_NOTE_IMMUTABLE: Kesinleştirilmiş (FINALIZED) klinik notlar doğrudan değiştirilemez. Lütfen zeyilname (amendment) ekleyiniz."
        )

    old_type = note.note_type
    old_content = note.content

    if note_type:
        note.note_type = note_type
    if content:
        note.content = content.strip()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=author_user,
        action="CLINICAL_NOTE_UPDATED",
        entity_type="clinical_note",
        entity_id=note.id,
        old_values={"note_type": old_type, "content": old_content},
        new_values={"note_type": note.note_type, "content": note.content}
    )

    db.commit()
    db.refresh(note)
    return note


def finalize_clinical_note(
    db: Session,
    clinic_id: int,
    note_id: int,
    actor_user: User,
) -> ClinicalNote:
    """
    Finalizes a clinical note (DRAFT -> FINALIZED).
    Once finalized, direct edits are blocked permanently.
    """
    note = db.query(ClinicalNote).filter(
        ClinicalNote.id == note_id,
        ClinicalNote.clinic_id == clinic_id
    ).with_for_update().first()

    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klinik not bulunamadı.")

    if note.is_finalized:
        return note  # Idempotent

    now_utc = datetime.now(timezone.utc)
    note.is_finalized = True
    note.finalized_at = now_utc
    note.finalized_by_user_id = actor_user.id

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="CLINICAL_NOTE_FINALIZED",
        entity_type="clinical_note",
        entity_id=note.id,
        new_values={"finalized_at": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(note)
    return note


def create_clinical_note_amendment(
    db: Session,
    clinic_id: int,
    note_id: int,
    actor_user: User,
    content: str,
    reason: str,
) -> ClinicalNoteAmendment:
    """
    Creates an append-only amendment for a finalized clinical note.
    """
    note = db.query(ClinicalNote).filter(
        ClinicalNote.id == note_id,
        ClinicalNote.clinic_id == clinic_id
    ).first()

    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klinik not bulunamadı.")

    if not note.is_finalized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Zeyilname (amendment) eklemek için klinik notun önce kesinleştirilmiş (FINALIZED) olması gerekir."
        )

    amendment = ClinicalNoteAmendment(
        clinic_id=clinic_id,
        clinical_note_id=note.id,
        content=content.strip(),
        reason=reason.strip(),
        created_by_user_id=actor_user.id,
    )
    db.add(amendment)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="CLINICAL_NOTE_AMENDED",
        entity_type="clinical_note",
        entity_id=note.id,
        new_values={"amendment_id": amendment.id, "reason": reason, "content": content}
    )

    db.commit()
    db.refresh(amendment)
    return amendment
