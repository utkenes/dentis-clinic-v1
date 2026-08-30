"""
Doktor Portal - Hastalarım Çalışma Alanı Uç Noktaları (Lazy Loading & İzolasyon Destekli).
"""

import json
from datetime import datetime, timezone
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.clinical import ClinicalRecord, ClinicalNote, ClinicalProcedure, TreatmentPlan, TreatmentPlanItem
from app.models.clinical_document import ClinicalDocument, DocumentType
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.models.consent import PatientConsent
from app.schemas.doctor_patient_workspace import (
    DoctorPatientListItem,
    DoctorPatientListResponse,
    PatientOverviewResponse,
)
from app.schemas.appointment import RandevuCevabi
from app.schemas.clinical import (
    ClinicalNoteResponse,
    ClinicalProcedureResponse,
    TreatmentPlanResponse,
)
from app.schemas.phase13 import (
    ClinicalDocumentResponse,
    PatientIntakeResponse,
    PatientConsentResponse,
)
from pydantic import BaseModel


class TimelineEvent(BaseModel):
    id: str
    event_type: str
    title: str
    description: Optional[str] = None
    event_date: datetime
from app.services.doctor_patient_relationship import verify_doctor_patient_relationship

router = APIRouter()


@router.get("/patients", response_model=DoctorPatientListResponse)
def hastalarimi_listele(
    q: Optional[str] = Query(None, description="Hasta adı, soyadı, telefon veya e-posta arama"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    has_upcoming_appointment: bool = Query(False, description="Sadece gelecek randevusu olan hastalar"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun ilişkili olduğu hastaları listeler.
    Kullanıcı arama, sayfalama ve gelecek randevu filtresini destekler.
    """
    now = datetime.now(timezone.utc)

    # Doktorun ilişkili olduğu hasta id'lerini getir
    appointment_patient_ids = (
        db.query(Appointment.patient_id)
        .filter(Appointment.doctor_id == mevcut_doktor.id, Appointment.clinic_id == mevcut_doktor.clinic_id)
        .subquery()
    )

    query = (
        db.query(Patient)
        .filter(Patient.clinic_id == mevcut_doktor.clinic_id)
        .filter(Patient.id.in_(appointment_patient_ids))
    )

    if q:
        arama_terimi = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Patient.first_name.ilike(arama_terimi),
                Patient.last_name.ilike(arama_terimi),
                Patient.phone.ilike(arama_terimi),
                Patient.email.ilike(arama_terimi),
            )
        )

    if has_upcoming_appointment:
        upcoming_patient_ids = (
            db.query(Appointment.patient_id)
            .filter(
                Appointment.doctor_id == mevcut_doktor.id,
                Appointment.start_datetime >= now,
                Appointment.status != AppointmentStatus.CANCELLED,
            )
            .subquery()
        )
        query = query.filter(Patient.id.in_(upcoming_patient_ids))

    total = query.count()
    patients = query.order_by(Patient.last_name, Patient.first_name).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for p in patients:
        # Son ve Gelecek Randevu
        last_app = (
            db.query(Appointment)
            .filter(Appointment.patient_id == p.id, Appointment.doctor_id == mevcut_doktor.id, Appointment.start_datetime < now)
            .order_by(desc(Appointment.start_datetime))
            .first()
        )
        next_app = (
            db.query(Appointment)
            .filter(
                Appointment.patient_id == p.id,
                Appointment.doctor_id == mevcut_doktor.id,
                Appointment.start_datetime >= now,
                Appointment.status != AppointmentStatus.CANCELLED,
            )
            .order_by(asc(Appointment.start_datetime))
            .first()
        )

        # Son İşlem
        latest_proc = (
            db.query(ClinicalProcedure)
            .filter(ClinicalProcedure.patient_id == p.id, ClinicalProcedure.clinic_id == mevcut_doktor.clinic_id)
            .order_by(desc(ClinicalProcedure.performed_at))
            .first()
        )

        # Intake Durumu ve Uyarı Tespiti
        latest_intake = (
            db.query(PatientIntake)
            .filter(PatientIntake.patient_id == p.id, PatientIntake.clinic_id == mevcut_doktor.clinic_id)
            .order_by(desc(PatientIntake.created_at))
            .first()
        )

        intake_stat = latest_intake.status if latest_intake else IntakeStatus.NOT_STARTED
        has_warning = False
        dob_str = None

        if latest_intake:
            if latest_intake.allergies or latest_intake.special_conditions or latest_intake.medical_history:
                has_warning = True
            if latest_intake.personal_info:
                try:
                    p_info = json.loads(latest_intake.personal_info) if isinstance(latest_intake.personal_info, str) else latest_intake.personal_info
                    if isinstance(p_info, dict) and "date_of_birth" in p_info:
                        dob_str = str(p_info["date_of_birth"])
                except Exception:
                    pass

        # Doküman sayısı
        doc_count = (
            db.query(ClinicalDocument)
            .filter(ClinicalDocument.patient_id == p.id, ClinicalDocument.clinic_id == mevcut_doktor.clinic_id, ClinicalDocument.is_deleted == False)
            .count()
        )

        items.append(
            DoctorPatientListItem(
                id=p.id,
                first_name=p.first_name,
                last_name=p.last_name,
                phone=p.phone,
                email=p.email,
                date_of_birth=dob_str,
                last_appointment=last_app.start_datetime if last_app else None,
                next_appointment=next_app.start_datetime if next_app else None,
                latest_procedure=latest_proc.procedure_name if latest_proc else None,
                has_intake_warning=has_warning,
                intake_status=intake_stat,
                document_count=doc_count,
            )
        )

    return DoctorPatientListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/patients/{patient_id}", response_model=PatientOverviewResponse)
def hasta_ozeti_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Hastanın Genel Bakış (Overview) özet bilgilerini döner.
    Performans için ağır sekmeler (randevular, dokümanlar vb.) ayrı endpoint'lerle lazy-load edilir.
    """
    patient = verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    now = datetime.now(timezone.utc)

    # Son Intake Formu ve Medikal Uyarılar
    latest_intake = (
        db.query(PatientIntake)
        .filter(PatientIntake.patient_id == patient_id, PatientIntake.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(PatientIntake.created_at))
        .first()
    )

    allergies_val = None
    special_cond_val = None
    medications_val = None
    dob_val = None
    warnings: List[str] = []

    if latest_intake:
        allergies_val = latest_intake.allergies
        special_cond_val = latest_intake.special_conditions
        medications_val = latest_intake.medications

        if allergies_val:
            warnings.append(f"Alerji Uyarısı: {allergies_val}")
        if special_cond_val:
            warnings.append(f"Özel Durum: {special_cond_val}")
        if latest_intake.medical_history:
            warnings.append(f"Tıbbi Geçmiş: {latest_intake.medical_history}")

        if latest_intake.personal_info:
            try:
                p_info = json.loads(latest_intake.personal_info) if isinstance(latest_intake.personal_info, str) else latest_intake.personal_info
                if isinstance(p_info, dict) and "date_of_birth" in p_info:
                    dob_val = str(p_info["date_of_birth"])
            except Exception:
                pass

    # Gelecek Randevu
    next_app = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.doctor_id == mevcut_doktor.id,
            Appointment.start_datetime >= now,
            Appointment.status != AppointmentStatus.CANCELLED,
        )
        .order_by(asc(Appointment.start_datetime))
        .first()
    )

    # Aktif Tedavi Planı Özeti
    active_plan = (
        db.query(TreatmentPlan)
        .filter(TreatmentPlan.patient_id == patient_id, TreatmentPlan.clinic_id == mevcut_doktor.clinic_id, TreatmentPlan.status == "ACTIVE")
        .order_by(desc(TreatmentPlan.created_at))
        .first()
    )
    plan_summary = active_plan.title if active_plan else None

    return PatientOverviewResponse(
        id=patient.id,
        clinic_id=patient.clinic_id,
        first_name=patient.first_name,
        last_name=patient.last_name,
        phone=patient.phone,
        email=patient.email,
        date_of_birth=dob_val,
        allergies=allergies_val,
        special_conditions=special_cond_val,
        medical_warnings=warnings,
        medications=medications_val,
        latest_intake_status=latest_intake.status if latest_intake else IntakeStatus.NOT_STARTED,
        next_appointment={
            "id": next_app.id,
            "start_datetime": next_app.start_datetime,
            "service_id": next_app.service_id,
            "status": next_app.status.value,
        }
        if next_app
        else None,
        active_treatment_plan_summary=plan_summary,
        created_at=patient.created_at,
    )


@router.get("/patients/{patient_id}/appointments", response_model=List[RandevuCevabi])
def hasta_randevularini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastanın tüm randevularını getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    return (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient_id, Appointment.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(Appointment.start_datetime))
        .all()
    )


@router.get("/patients/{patient_id}/clinical-history")
def hasta_klinik_gecmisini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastanın klinik not ve yapılan işlem geçmişini getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)

    notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == patient_id, ClinicalNote.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(ClinicalNote.created_at))
        .all()
    )

    procedures = (
        db.query(ClinicalProcedure)
        .filter(ClinicalProcedure.patient_id == patient_id, ClinicalProcedure.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(ClinicalProcedure.performed_at))
        .all()
    )

    return {
        "notes": [
            {
                "id": n.id,
                "note_type": n.note_type,
                "content": n.content,
                "created_at": n.created_at,
            }
            for n in notes
        ],
        "procedures": [
            {
                "id": p.id,
                "procedure_name": p.procedure_name,
                "performed_at": p.performed_at,
                "notes": p.notes,
            }
            for p in procedures
        ],
    }


@router.get("/patients/{patient_id}/treatment-plans", response_model=List[TreatmentPlanResponse])
def hasta_tedavi_planlarini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastanın tedavi planlarını getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    return (
        db.query(TreatmentPlan)
        .filter(TreatmentPlan.patient_id == patient_id, TreatmentPlan.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(TreatmentPlan.created_at))
        .all()
    )


@router.get("/patients/{patient_id}/documents", response_model=List[ClinicalDocumentResponse])
def hasta_dokumanlarini_getir(
    patient_id: int,
    document_type: Optional[DocumentType] = Query(None),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastaya ait klinik dokümanları getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    query = db.query(ClinicalDocument).filter(
        ClinicalDocument.patient_id == patient_id,
        ClinicalDocument.clinic_id == mevcut_doktor.clinic_id,
        ClinicalDocument.is_deleted == False,
    )
    if document_type:
        query = query.filter(ClinicalDocument.document_type == document_type)

    return query.order_by(desc(ClinicalDocument.document_date)).all()


@router.get("/patients/{patient_id}/x-rays", response_model=List[ClinicalDocumentResponse])
def hasta_rontgenlerini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastaya ait röntgen / dental görüntüleme dokümanlarını getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    xray_types = [
        DocumentType.PANORAMIC_XRAY,
        DocumentType.PERIAPICAL_XRAY,
        DocumentType.BITEWING_XRAY,
        DocumentType.CBCT,
        DocumentType.INTRAORAL_PHOTO,
        DocumentType.EXTRAORAL_PHOTO,
    ]
    return (
        db.query(ClinicalDocument)
        .filter(
            ClinicalDocument.patient_id == patient_id,
            ClinicalDocument.clinic_id == mevcut_doktor.clinic_id,
            ClinicalDocument.document_type.in_(xray_types),
            ClinicalDocument.is_deleted == False,
        )
        .order_by(desc(ClinicalDocument.document_date))
        .all()
    )


@router.get("/patients/{patient_id}/intake", response_model=List[PatientIntakeResponse])
def hasta_intake_gecmisini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastanın tüm anamnez / intake form geçmişini ve versiyonlarını getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    return (
        db.query(PatientIntake)
        .filter(PatientIntake.patient_id == patient_id, PatientIntake.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(PatientIntake.version))
        .all()
    )


@router.get("/patients/{patient_id}/consents", response_model=List[PatientConsentResponse])
def hasta_onam_formlarini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastaya ait onay formlarını (Consents) getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    return (
        db.query(PatientConsent)
        .filter(PatientConsent.patient_id == patient_id, PatientConsent.clinic_id == mevcut_doktor.clinic_id)
        .order_by(desc(PatientConsent.created_at))
        .all()
    )


@router.get("/patients/{patient_id}/timeline", response_model=List[TimelineEvent])
def hasta_zaman_cizelgesini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """Lazy-Loaded: Hastaya ait kronolojik zaman çizelgesini (Timeline) getirir."""
    verify_doctor_patient_relationship(db, mevcut_doktor, patient_id)
    events: List[TimelineEvent] = []

    # Randevular
    apps = db.query(Appointment).filter(Appointment.patient_id == patient_id, Appointment.clinic_id == mevcut_doktor.clinic_id).all()
    for a in apps:
        events.append(
            TimelineEvent(
                id=f"app_{a.id}",
                event_type="APPOINTMENT",
                title=f"Randevu ({a.status.value})",
                description=a.notes,
                event_date=a.start_datetime,
            )
        )

    # Notlar
    notes = db.query(ClinicalNote).filter(ClinicalNote.patient_id == patient_id, ClinicalNote.clinic_id == mevcut_doktor.clinic_id).all()
    for n in notes:
        events.append(
            TimelineEvent(
                id=f"note_{n.id}",
                event_type="CLINICAL_NOTE",
                title=f"Klinik Not ({n.note_type})",
                description=n.content,
                event_date=n.created_at,
            )
        )

    # İşlemler
    procs = db.query(ClinicalProcedure).filter(ClinicalProcedure.patient_id == patient_id, ClinicalProcedure.clinic_id == mevcut_doktor.clinic_id).all()
    for p in procs:
        events.append(
            TimelineEvent(
                id=f"proc_{p.id}",
                event_type="PROCEDURE",
                title=f"Uygulanan İşlem: {p.procedure_name}",
                description=p.notes,
                event_date=p.performed_at,
            )
        )

    # Dokümanlar
    docs = db.query(ClinicalDocument).filter(ClinicalDocument.patient_id == patient_id, ClinicalDocument.clinic_id == mevcut_doktor.clinic_id, ClinicalDocument.is_deleted == False).all()
    for d in docs:
        events.append(
            TimelineEvent(
                id=f"doc_{d.id}",
                event_type="DOCUMENT",
                title=f"Doküman Yüklendi: {d.title}",
                description=f"Tür: {d.document_type.value}",
                event_date=d.document_date,
            )
        )

    events.sort(key=lambda x: x.event_date, reverse=True)
    return events
