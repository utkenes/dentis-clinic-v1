"""
Doktor-Hasta İlişkisi ve İzolasyon Doğrulama Servisi.
"""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.clinical import ClinicalRecord, ClinicalNote, ClinicalProcedure, TreatmentPlan


def verify_doctor_patient_relationship(
    db: Session,
    doctor: Doctor,
    patient_id: int,
) -> Patient:
    """
    Doktorun belirtilen hastaya erişim yetkisi olup olmadığını doğrular.
    
    ZORUNLU KURALLAR:
    1. Multi-Tenant İzolasyonu: Hasta mutlaka doktor ile aynı kliniğe (clinic_id) ait olmalıdır.
    2. İlişki Şartı: Hasta aynı klinikte olsa bile TEK BAŞINA klinik üyeliği YETMEZ!
       Doktorun ilgili hasta ile en az:
       - 1 Randevusu (Appointment.doctor_id == doctor.id), VEYA
       - 1 Klinik Notu / İşlemi (author_user_id / performed_by_user_id == doctor.user_id), VEYA
       - 1 Tedavi Planı (created_by_user_id == doctor.user_id)
       bulunmalıdır.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta kaydı bulunamadı.",
        )

    # 1. Multi-Tenant İzolasyonu
    if patient.clinic_id != doctor.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farklı bir kliniğe ait hastanın detaylarına erişilemez.",
        )

    # 2. Doktor-Hasta İlişkisi Kontrolü (Randevu, Klinik Not/İşlem veya Tedavi Planı)
    has_appointment = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.clinic_id == doctor.clinic_id,
            Appointment.doctor_id == doctor.id,
        )
        .first()
        is not None
    )

    has_clinical_note = (
        db.query(ClinicalNote)
        .filter(
            ClinicalNote.patient_id == patient_id,
            ClinicalNote.clinic_id == doctor.clinic_id,
            ClinicalNote.author_user_id == doctor.user_id,
        )
        .first()
        is not None
    )

    has_clinical_procedure = (
        db.query(ClinicalProcedure)
        .filter(
            ClinicalProcedure.patient_id == patient_id,
            ClinicalProcedure.clinic_id == doctor.clinic_id,
            ClinicalProcedure.performed_by_user_id == doctor.user_id,
        )
        .first()
        is not None
    )

    has_treatment_plan = (
        db.query(TreatmentPlan)
        .filter(
            TreatmentPlan.patient_id == patient_id,
            TreatmentPlan.clinic_id == doctor.clinic_id,
            TreatmentPlan.created_by_user_id == doctor.user_id,
        )
        .first()
        is not None
    )

    if not (has_appointment or has_clinical_note or has_clinical_procedure or has_treatment_plan):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu hastayla henüz ilişkili bir randevunuz veya klinik kaydınız bulunmamaktadır.",
        )

    return patient
