from datetime import datetime, timezone
from typing import Any, List
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, get_user_clinic_id

from app.models.user import User
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.patient import PatientResponse
from app.schemas.admin_search import (
    GlobalSearchResponse,
    GlobalSearchResultItem,
    AppointmentSummary,
)

router = APIRouter()


@router.get("", response_model=GlobalSearchResponse)
def global_admin_arama(
    q: str = Query(..., min_length=2, description="Arama sorgusu (en az 2 karakter: ad, soyad, telefon, e-posta, TCKN veya Randevu ID)"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Global Admin Arama Uç Noktası.
    Multi-tenant hasta verileri, telefon, TCKN, randevu id araması yapar.
    Her hasta için son ve gelecek randevu özetlerini türeterek döndürür.
    """
    clean_q = q.strip()
    if len(clean_q) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Arama sorgusu en az 2 karakter olmalıdır."
        )

    clinic_id = get_user_clinic_id(mevcut_personel, db)

    now_utc = datetime.now(timezone.utc)

    patient_query = db.query(Patient).filter(
        Patient.clinic_id == clinic_id,
        Patient.is_archived == False,
    )

    # Check if query is a numeric ID matching an appointment directly
    matched_patient_ids_from_app = []
    if clean_q.isdigit():
        app_id = int(clean_q)
        app_match = db.query(Appointment.patient_id).filter(
            Appointment.clinic_id == clinic_id,
            Appointment.id == app_id
        ).first()
        if app_match:
            matched_patient_ids_from_app.append(app_match.patient_id)

    search_filter = or_(
        Patient.first_name.ilike(f"%{clean_q}%"),
        Patient.last_name.ilike(f"%{clean_q}%"),
        Patient.phone.ilike(f"%{clean_q}%"),
        Patient.email.ilike(f"%{clean_q}%"),
        Patient.identity_number.ilike(f"%{clean_q}%"),
    )

    if matched_patient_ids_from_app:
        search_filter = or_(search_filter, Patient.id.in_(matched_patient_ids_from_app))

    patient_query = patient_query.filter(search_filter)
    total_count = patient_query.count()

    offset = (page - 1) * limit
    patients = patient_query.order_by(Patient.created_at.desc()).offset(offset).limit(limit).all()

    items: List[GlobalSearchResultItem] = []

    for pat in patients:
        pat_resp = PatientResponse.model_validate(pat)

        # Last past appointment
        last_app = (
            db.query(Appointment)
            .options(joinedload(Appointment.doctor), joinedload(Appointment.service))
            .filter(
                Appointment.clinic_id == clinic_id,
                Appointment.patient_id == pat.id,
                Appointment.start_datetime <= now_utc,
            )
            .order_by(Appointment.start_datetime.desc())
            .first()
        )

        # Next upcoming appointment
        next_app = (
            db.query(Appointment)
            .options(joinedload(Appointment.doctor), joinedload(Appointment.service))
            .filter(
                Appointment.clinic_id == clinic_id,
                Appointment.patient_id == pat.id,
                Appointment.start_datetime > now_utc,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
            )
            .order_by(Appointment.start_datetime.asc())
            .first()
        )

        last_summary = None
        if last_app:
            doc_name = f"Dr. {last_app.doctor.first_name} {last_app.doctor.last_name}" if last_app.doctor else "Doktor"
            srv_name = last_app.service.name if last_app.service else "Hizmet"
            last_summary = AppointmentSummary(
                id=last_app.id,
                start_datetime=last_app.start_datetime,
                end_datetime=last_app.end_datetime,
                status=last_app.status.value,
                doctor_name=doc_name,
                service_name=srv_name,
            )

        next_summary = None
        if next_app:
            doc_name = f"Dr. {next_app.doctor.first_name} {next_app.doctor.last_name}" if next_app.doctor else "Doktor"
            srv_name = next_app.service.name if next_app.service else "Hizmet"
            next_summary = AppointmentSummary(
                id=next_app.id,
                start_datetime=next_app.start_datetime,
                end_datetime=next_app.end_datetime,
                status=next_app.status.value,
                doctor_name=doc_name,
                service_name=srv_name,
            )

        items.append(GlobalSearchResultItem(
            patient=pat_resp,
            last_appointment=last_summary,
            next_appointment=next_summary,
        ))

    return GlobalSearchResponse(
        query=clean_q,
        total=total_count,
        page=page,
        limit=limit,
        items=items,
    )
