import csv
import io
from typing import List
from sqlalchemy.orm import Session, joinedload

from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog


def export_patients_csv(db: Session, clinic_id: int) -> str:
    """
    Exports clinic patients to CSV format with tenant isolation.
    """
    patients = (
        db.query(Patient)
        .filter(Patient.clinic_id == clinic_id, Patient.is_archived == False)
        .order_by(Patient.id.asc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "First Name", "Last Name", "Phone", "Email", "Date of Birth", "Identity Number", "Created At"])

    for p in patients:
        writer.writerow([
            p.id,
            p.first_name,
            p.last_name,
            p.phone,
            p.email,
            p.date_of_birth or "",
            p.identity_number or "",
            p.created_at.isoformat() if p.created_at else "",
        ])

    return output.getvalue()


def export_appointments_csv(db: Session, clinic_id: int) -> str:
    """
    Exports clinic appointments to CSV format with tenant isolation.
    """
    appointments = (
        db.query(Appointment)
        .options(joinedload(Appointment.patient), joinedload(Appointment.doctor), joinedload(Appointment.service))
        .filter(Appointment.clinic_id == clinic_id)
        .order_by(Appointment.start_datetime.desc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Patient Name", "Doctor Name", "Service Name",
        "Start Time", "End Time", "Status", "Cancellation Reason", "Rescheduled From ID", "Created At"
    ])

    for a in appointments:
        patient_name = f"{a.patient.first_name} {a.patient.last_name}" if a.patient else ""
        doctor_name = f"{a.doctor.first_name} {a.doctor.last_name}" if a.doctor else ""
        service_name = a.service.name if a.service else ""
        writer.writerow([
            a.id,
            patient_name,
            doctor_name,
            service_name,
            a.start_datetime.isoformat() if a.start_datetime else "",
            a.end_datetime.isoformat() if a.end_datetime else "",
            a.status.value if hasattr(a.status, 'value') else a.status,
            a.cancellation_reason or "",
            a.rescheduled_from_appointment_id or "",
            a.created_at.isoformat() if a.created_at else "",
        ])

    return output.getvalue()


def export_audit_logs_csv(db: Session, clinic_id: int) -> str:
    """
    Exports clinic audit logs to CSV format with tenant isolation.
    """
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.clinic_id == clinic_id)
        .order_by(AuditLog.created_at.desc())
        .limit(1000)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Timestamp", "Actor Role", "Actor User ID", "Action", "Entity Type", "Entity ID"])

    for l in logs:
        writer.writerow([
            l.id,
            l.created_at.isoformat() if l.created_at else "",
            l.actor_role,
            l.actor_user_id or "",
            l.action,
            l.entity_type,
            l.entity_id,
        ])

    return output.getvalue()
