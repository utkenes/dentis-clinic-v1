from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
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
        if app.arrived_at:
            events.append(TimelineEvent(
                id=f"appointment-arrived-{app.id}",
                event_type="OPERATIONAL",
                title="Kliniğe Giriş Yapıldı (Check-In)",
                description=f"Randevu #{app.id}",
                timestamp=app.arrived_at,
                metadata={"appointment_id": app.id},
            ))
        if app.treatment_started_at:
            events.append(TimelineEvent(
                id=f"appointment-treatment-started-{app.id}",
                event_type="OPERATIONAL",
                title="Tedavi Başladı",
                description=f"Randevu #{app.id}",
                timestamp=app.treatment_started_at,
                metadata={"appointment_id": app.id},
            ))
        if app.completed_at:
            events.append(TimelineEvent(
                id=f"appointment-completed-{app.id}",
                event_type="OPERATIONAL",
                title="Randevu Tamamlandı",
                description=f"Randevu #{app.id}",
                timestamp=app.completed_at,
                metadata={"appointment_id": app.id},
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

    # 6. Prescriptions
    from app.models.prescription import Prescription, PrescriptionStatus
    rx_query = db.query(Prescription).filter(
        Prescription.patient_id == patient.id,
        Prescription.clinic_id == request_user.clinic_id,
    )
    if request_user.role == UserRole.PATIENT:
        rx_query = rx_query.filter(Prescription.status == PrescriptionStatus.ISSUED)
    
    for rx in rx_query.all():
        events.append(TimelineEvent(
            id=f"prescription-{rx.id}",
            event_type="PRESCRIPTION",
            title=f"Reçete ({rx.status.value})",
            description=rx.notes or f"{len(rx.items)} Kalem İlaç",
            timestamp=rx.issued_at or rx.created_at,
            metadata={"prescription_id": rx.id, "status": rx.status.value},
        ))

    # 7. Patient Care Instructions
    from app.models.instruction import PatientInstruction
    instructions = db.query(PatientInstruction).filter(
        PatientInstruction.patient_id == patient.id,
        PatientInstruction.clinic_id == request_user.clinic_id,
    ).all()
    for inst in instructions:
        events.append(TimelineEvent(
            id=f"instruction-{inst.id}",
            event_type="INSTRUCTION",
            title=f"Bakım Talimatı: {inst.title}",
            description=inst.content_snapshot[:150] + ("..." if len(inst.content_snapshot) > 150 else ""),
            timestamp=inst.issued_at,
            metadata={"instruction_id": inst.id},
        ))

    # 8. Dental Lab Jobs
    from app.models.dental_lab import LabJob, LabJobStatus
    from app.services.lab_service import calculate_lab_job_derived_properties
    lab_jobs = db.query(LabJob).filter(
        LabJob.patient_id == patient.id,
        LabJob.clinic_id == request_user.clinic_id,
    ).all()
    for job in lab_jobs:
        is_overdue, patient_text = calculate_lab_job_derived_properties(job)
        disp_title = f"Laboratuvar İşi ({patient_text})" if request_user.role == UserRole.PATIENT else f"Lab İşi: {job.job_type.value} ({job.status.value})"
        disp_desc = f"Diş: {job.tooth_numbers or 'Genel'}" if request_user.role == UserRole.PATIENT else f"Materyal: {job.material or '-'}, Renk: {job.shade or '-'}"
        events.append(TimelineEvent(
            id=f"labjob-{job.id}",
            event_type="LAB_JOB",
            title=disp_title,
            description=disp_desc,
            timestamp=job.returned_at or job.delivered_at or job.created_at,
            metadata={"lab_job_id": job.id, "status": job.status.value, "is_overdue": is_overdue},
        ))

    # 9. Recalls
    from app.models.recall_task import Recall, RecallStatus
    recall_query = db.query(Recall).filter(
        Recall.patient_id == patient.id,
        Recall.clinic_id == request_user.clinic_id,
    )
    if request_user.role == UserRole.PATIENT:
        recall_query = recall_query.filter(Recall.status.in_([RecallStatus.SCHEDULED, RecallStatus.COMPLETED]))

    for rec in recall_query.all():
        events.append(TimelineEvent(
            id=f"recall-{rec.id}",
            event_type="RECALL",
            title=f"Kontrol / Takip ({rec.recall_type.value})",
            description=f"Durum: {rec.status.value} | Tarih: {rec.due_date.strftime('%d.%m.%Y')}",
            timestamp=rec.completed_at or datetime.combine(rec.due_date, datetime.min.time()).replace(tzinfo=timezone.utc),
            metadata={"recall_id": rec.id, "status": rec.status.value},
        ))

    # 10. Clinical Tasks (EXCLUDED FOR PATIENT ROLE)
    if request_user.role != UserRole.PATIENT:
        from app.models.recall_task import ClinicalTask
        tasks = db.query(ClinicalTask).filter(
            ClinicalTask.patient_id == patient.id,
            ClinicalTask.clinic_id == request_user.clinic_id,
        ).all()
        for t in tasks:
            events.append(TimelineEvent(
                id=f"task-{t.id}",
                event_type="CLINICAL_TASK",
                title=f"Klinik Görev: {t.title}",
                description=f"Durum: {t.status.value} | Öncelik: {t.priority.value}",
                timestamp=t.completed_at or t.created_at,
                metadata={"task_id": t.id, "status": t.status.value},
            ))

    def ensure_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    # Sort descending by timestamp
    events.sort(key=lambda e: ensure_utc(e.timestamp), reverse=True)
    return events
