from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.prescription import PrescriptionCreateInput, PrescriptionUpdateInput
from app.services import audit_service, notification_service
from app.models.notification import NotificationChannel
from app.services.doctor_patient_relationship import verify_doctor_patient_relationship


def create_draft_prescription(
    db: Session,
    doctor: Doctor,
    patient_id: int,
    input_data: PrescriptionCreateInput,
    actor_user: User,
) -> Prescription:
    """
    Doktor hasta için DRAFT reçete oluşturur.
    """
    patient = verify_doctor_patient_relationship(db, doctor, patient_id)

    prescription = Prescription(
        clinic_id=doctor.clinic_id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_id=input_data.appointment_id,
        created_by_user_id=actor_user.id,
        status=PrescriptionStatus.DRAFT,
        notes=input_data.notes,
    )
    db.add(prescription)
    db.flush()

    for idx, item in enumerate(input_data.items):
        p_item = PrescriptionItem(
            prescription_id=prescription.id,
            medication_name=item.medication_name,
            dosage=item.dosage,
            route=item.route or "oral",
            frequency=item.frequency,
            duration=item.duration,
            instructions=item.instructions,
            sort_order=item.sort_order if item.sort_order is not None else idx,
        )
        db.add(p_item)

    db.flush()
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="PRESCRIPTION_DRAFT_CREATED",
        entity_type="PRESCRIPTION",
        entity_id=prescription.id,
        new_values={"patient_id": patient.id, "doctor_id": doctor.id, "item_count": len(input_data.items)},
    )
    db.commit()
    db.refresh(prescription)
    return prescription


def update_draft_prescription(
    db: Session,
    doctor: Doctor,
    prescription_id: int,
    input_data: PrescriptionUpdateInput,
    actor_user: User,
) -> Prescription:
    """
    Sadece DRAFT durumundaki reçeteyi günceller. ISSUED/CANCELLED durumunda HTTP 409 fırlatır.
    """
    rx = db.query(Prescription).filter(
        Prescription.id == prescription_id,
        Prescription.clinic_id == doctor.clinic_id,
        Prescription.doctor_id == doctor.id,
    ).first()

    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reçete bulunamadı.")

    if rx.status != PrescriptionStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Onaylanmış veya iptal edilmiş ({rx.status.value}) reçeteler değiştirilemez. Yeni reçete oluşturunuz.",
        )

    if input_data.notes is not None:
        rx.notes = input_data.notes

    if input_data.items is not None:
        # Mevcut kalemleri temizle ve yenilerini ekle
        db.query(PrescriptionItem).filter(PrescriptionItem.prescription_id == rx.id).delete()
        for idx, item in enumerate(input_data.items):
            p_item = PrescriptionItem(
                prescription_id=rx.id,
                medication_name=item.medication_name,
                dosage=item.dosage,
                route=item.route or "oral",
                frequency=item.frequency,
                duration=item.duration,
                instructions=item.instructions,
                sort_order=item.sort_order if item.sort_order is not None else idx,
            )
            db.add(p_item)

    db.flush()
    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="PRESCRIPTION_DRAFT_UPDATED",
        entity_type="PRESCRIPTION",
        entity_id=rx.id,
    )
    db.commit()
    db.refresh(rx)
    return rx


def issue_prescription(
    db: Session,
    doctor: Doctor,
    prescription_id: int,
    actor_user: User,
) -> Prescription:
    """
    Reçeteyi resmileştirir (ISSUED). Reçete artık değiştirilemez klinik snapshot olur.
    """
    rx = db.query(Prescription).filter(
        Prescription.id == prescription_id,
        Prescription.clinic_id == doctor.clinic_id,
        Prescription.doctor_id == doctor.id,
    ).first()

    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reçete bulunamadı.")

    if rx.status == PrescriptionStatus.ISSUED:
        return rx  # Idempotent return

    if rx.status == PrescriptionStatus.CANCELLED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="İptal edilmiş reçete resmileştirilemez.")

    rx.status = PrescriptionStatus.ISSUED
    rx.issued_at = datetime.now(timezone.utc)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="PRESCRIPTION_ISSUED",
        entity_type="PRESCRIPTION",
        entity_id=rx.id,
        new_values={"status": "ISSUED", "issued_at": rx.issued_at.isoformat()},
    )

    # Hasta kullanıcısı varsa in-app bildirim gönder
    patient = db.query(Patient).filter(Patient.id == rx.patient_id).first()
    if patient and patient.user_id:
        notification_service.bildirim_olustur(
            db=db,
            clinic_id=rx.clinic_id,
            user_id=patient.user_id,
            title="Yeni Reçete Tanımlandı",
            body=f"Dr. {doctor.first_name} {doctor.last_name} tarafından yeni reçeteniz tanımlandı.",
            event_key=f"prescription:{rx.id}:issued",
            channel=NotificationChannel.IN_APP.value,
        )

    db.commit()
    db.refresh(rx)
    return rx


def cancel_prescription(
    db: Session,
    doctor: Doctor,
    prescription_id: int,
    actor_user: User,
) -> Prescription:
    """
    Reçeteyi iptal eder (CANCELLED). Tarihçede saklanır.
    """
    rx = db.query(Prescription).filter(
        Prescription.id == prescription_id,
        Prescription.clinic_id == doctor.clinic_id,
        Prescription.doctor_id == doctor.id,
    ).first()

    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reçete bulunamadı.")

    if rx.status == PrescriptionStatus.CANCELLED:
        return rx

    eski_durum = rx.status.value
    rx.status = PrescriptionStatus.CANCELLED
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="PRESCRIPTION_CANCELLED",
        entity_type="PRESCRIPTION",
        entity_id=rx.id,
        old_values={"status": eski_durum},
        new_values={"status": "CANCELLED"},
    )
    db.commit()
    db.refresh(rx)
    return rx


def get_patient_prescriptions(
    db: Session,
    clinic_id: int,
    patient_id: int,
    status_filter: Optional[PrescriptionStatus] = None,
    is_patient_user: bool = False,
) -> List[Prescription]:
    """
    Hastaya ait reçeteleri getirir. PATIENT rolü sadece ISSUED reçeteleri görebilir.
    """
    query = db.query(Prescription).filter(
        Prescription.patient_id == patient_id,
        Prescription.clinic_id == clinic_id,
    )
    if is_patient_user:
        query = query.filter(Prescription.status == PrescriptionStatus.ISSUED)
    elif status_filter:
        query = query.filter(Prescription.status == status_filter)

    return query.order_by(Prescription.created_at.desc()).all()
