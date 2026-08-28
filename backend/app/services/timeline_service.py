from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.patient_intake import PatientIntake
from app.models.clinical_document import ClinicalDocument
from app.models.clinical import ClinicalRecord, ClinicalProcedure, ClinicalNote, TreatmentPlan
from app.models.consent import PatientConsent
from app.schemas.phase13 import TimelineEvent


def get_patient_timeline(
    db: Session,
    request_user: User,
    patient_id: int,
) -> List[TimelineEvent]:
    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.clinic_id == request_user.clinic_id,
    ).first()

    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı.")

    # Ownership check for patient role
    if request_user.role == UserRole.PATIENT:
        if patient.user_id != request_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu hastanın zaman tüneline erişim yetkiniz yok.")

    events: List[TimelineEvent] = []

    # 1. Appointments
    appointments = db.query(Appointment).filter(
        Appointment.patient_id == patient.id,
        Appointment.clinic_id == request_user.clinic_id,
    ).all()
    for app in appointments:
        events.append(TimelineEvent(
            id=f"appointment-{app.id}",
            event_type="APPOINTMENT",
            title=f"Randevu ({app.status.value})",
            description=f"Hizmet ID: {app.service_id}",
            timestamp=app.start_datetime,
            metadata={"appointment_id": app.id, "status": app.status.value},
        ))

    # 2. Patient Intakes
    intakes = db.query(PatientIntake).filter(
        PatientIntake.patient_id == patient.id,
        PatientIntake.clinic_id == request_user.clinic_id,
    ).all()
    for intake in intakes:
        if intake.submitted_at:
            events.append(TimelineEvent(
                id=f"intake-{intake.id}",
                event_type="INTAKE",
                title=f"Anamnez / Hasta Ön Bilgi Formu (v{intake.version})",
                description=f"Durum: {intake.status.value}",
                timestamp=intake.submitted_at,
                metadata={"intake_id": intake.id, "version": intake.version, "status": intake.status.value},
            ))

    # 3. Clinical Documents & X-Rays
    doc_query = db.query(ClinicalDocument).filter(
        ClinicalDocument.patient_id == patient.id,
        ClinicalDocument.clinic_id == request_user.clinic_id,
        ClinicalDocument.is_deleted == False,
    )
    if request_user.role == UserRole.PATIENT:
        doc_query = doc_query.filter(ClinicalDocument.patient_visible == True)

    docs = doc_query.all()
    for doc in docs:
        events.append(TimelineEvent(
            id=f"document-{doc.id}",
            event_type="DOCUMENT",
            title=f"Klinik Belge: {doc.title}",
            description=f"Tür: {doc.document_type.value} | Dosya: {doc.file_name}",
            timestamp=doc.document_date,
            metadata={
                "document_id": doc.id,
                "document_type": doc.document_type.value,
                "file_name": doc.file_name,
                "patient_visible": doc.patient_visible,
                "checksum_sha256": doc.checksum_sha256,
            },
        ))

    # 4. Clinical Record (Procedures, Notes, Treatment Plans)
    clinical_record = db.query(ClinicalRecord).filter(
        ClinicalRecord.patient_id == patient.id,
        ClinicalRecord.clinic_id == request_user.clinic_id,
    ).first()

    if clinical_record:
        procedures = db.query(ClinicalProcedure).filter(ClinicalProcedure.clinical_record_id == clinical_record.id).all()
        for proc in procedures:
            events.append(TimelineEvent(
                id=f"procedure-{proc.id}",
                event_type="PROCEDURE",
                title=f"Uygulanan Tedavi: {proc.procedure_name}",
                description=proc.notes,
                timestamp=proc.performed_at,
                metadata={"procedure_id": proc.id},
            ))

        notes = db.query(ClinicalNote).filter(ClinicalNote.clinical_record_id == clinical_record.id).all()
        for note in notes:
            events.append(TimelineEvent(
                id=f"note-{note.id}",
                event_type="NOTE",
                title=f"Klinik Not ({note.note_type})",
                description=note.content,
                timestamp=note.created_at,
                metadata={"note_id": note.id, "note_type": note.note_type},
            ))

    # 5. Patient Consents
    consents = db.query(PatientConsent).filter(
        PatientConsent.patient_id == patient.id,
        PatientConsent.clinic_id == request_user.clinic_id,
    ).all()
    for consent in consents:
        events.append(TimelineEvent(
            id=f"consent-{consent.id}",
            event_type="CONSENT",
            title=f"Rıza Formu ({consent.status.value})",
            description=f"Şablon v{consent.template_version}",
            timestamp=consent.accepted_at or consent.declined_at or consent.created_at,
            metadata={"consent_id": consent.id, "status": consent.status.value},
        ))

    # Sort descending by timestamp
    events.sort(key=lambda e: e.timestamp, reverse=True)
    return events
