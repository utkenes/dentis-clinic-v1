from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir, mevcut_kullaniciyi_getir
from app.models.doctor import Doctor
from app.models.user import User
from app.models.dental_lab import LabJobStatus
from app.schemas.dental_lab import (
    LabJobCreateInput,
    LabJobUpdateInput,
    LabJobStatusUpdateInput,
    LabJobResponse,
    LabJobMetricsResponse,
)
from app.services import lab_service

router = APIRouter()


@router.get("/lab-jobs", response_model=List[LabJobResponse])
def doktor_laboratuvar_islerini_listele(
    patient_id: Optional[int] = Query(None),
    status_filter: Optional[LabJobStatus] = Query(None),
    overdue_only: bool = Query(False),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    """
    Doktor kendi laboratuvar işlerini listeler.
    """
    jobs = lab_service.get_lab_jobs_list(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        doctor_id=mevcut_doktor.id,
        patient_id=patient_id,
        status_filter=status_filter,
        overdue_only=overdue_only,
    )
    res = []
    for j in jobs:
        is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(j)
        j_dto = LabJobResponse.model_validate(j)
        j_dto.is_overdue = is_overdue
        j_dto.patient_status_text = patient_text
        res.append(j_dto)

    return res


@router.get("/lab-jobs/metrics", response_model=LabJobMetricsResponse)
def doktor_laboratuvar_metriklerini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    """
    Doktorun kendi laboratuvar işleri için operasyonel metrikler.
    """
    return lab_service.get_lab_job_metrics(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        doctor_id=mevcut_doktor.id,
    )


@router.post("/lab-jobs", response_model=LabJobResponse, status_code=status.HTTP_201_CREATED)
def laboratuvar_isi_olustur(
    input_data: LabJobCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Doktor hastası için DRAFT laboratuvar işi oluşturur.
    """
    job = lab_service.create_lab_job(
        db=db,
        doctor=mevcut_doktor,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(job)
    j_dto = LabJobResponse.model_validate(job)
    j_dto.is_overdue = is_overdue
    j_dto.patient_status_text = patient_text
    return j_dto


@router.patch("/lab-jobs/{job_id}", response_model=LabJobResponse)
def taslak_laboratuvar_isimi_guncelle(
    job_id: int,
    input_data: LabJobUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Doktor kendi DRAFT durumundaki laboratuvar işinin renk, materyal, diş nosu vb. günceller.
    """
    job = lab_service.update_draft_lab_job(
        db=db,
        doctor=mevcut_doktor,
        job_id=job_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(job)
    j_dto = LabJobResponse.model_validate(job)
    j_dto.is_overdue = is_overdue
    j_dto.patient_status_text = patient_text
    return j_dto


@router.patch("/lab-jobs/{job_id}/status", response_model=LabJobResponse)
def doktor_laboratuvar_durumu_guncelle(
    job_id: int,
    input_data: LabJobStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Doktor laboratuvar işinin durumunu günceller.
    """
    job = lab_service.update_lab_job_status(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        job_id=job_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
        doctor=mevcut_doktor,
    )
    is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(job)
    j_dto = LabJobResponse.model_validate(job)
    j_dto.is_overdue = is_overdue
    j_dto.patient_status_text = patient_text
    return j_dto
