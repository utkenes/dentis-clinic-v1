from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir, mevcut_kullaniciyi_getir, get_user_clinic_id
from app.models.user import User, UserRole
from app.models.dental_lab import LabJobStatus
from app.schemas.dental_lab import (
    DentalLabCreateInput,
    DentalLabUpdateInput,
    DentalLabResponse,
    LabJobStatusUpdateInput,
    LabJobResponse,
    LabJobMetricsResponse,
)
from app.services import lab_service

router = APIRouter()


@router.get("/labs", response_model=List[DentalLabResponse])
def laboratuvarlari_listele(
    active_only: bool = Query(True),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    ADMIN, STAFF ve DOCTOR dental laboratuvarları listeler.
    """
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    return lab_service.list_dental_labs(
        db=db,
        clinic_id=clinic_id,
        active_only=active_only,
    )


@router.post("/labs", response_model=DentalLabResponse, status_code=status.HTTP_201_CREATED)
def laboratuvar_ekle(
    input_data: DentalLabCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    """
    ADMIN yeni dental laboratuvar ekler.
    """
    clinic_id = get_user_clinic_id(mevcut_admin, db)
    return lab_service.create_dental_lab(
        db=db,
        clinic_id=clinic_id,
        input_data=input_data,
        actor_user=mevcut_admin,
    )


@router.patch("/labs/{lab_id}", response_model=DentalLabResponse)
def laboratuvar_guncelle(
    lab_id: int,
    input_data: DentalLabUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    """
    ADMIN laboratuvar bilgilerini günceller veya soft-deactivate (is_active: false) eder.
    """
    clinic_id = get_user_clinic_id(mevcut_admin, db)
    return lab_service.update_dental_lab(
        db=db,
        clinic_id=clinic_id,
        lab_id=lab_id,
        input_data=input_data,
        actor_user=mevcut_admin,
    )


@router.get("/lab-jobs", response_model=List[LabJobResponse])
def tum_laboratuvar_islerini_listele(
    doctor_id: Optional[int] = Query(None),
    patient_id: Optional[int] = Query(None),
    status_filter: Optional[LabJobStatus] = Query(None),
    overdue_only: bool = Query(False),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    ADMIN, STAFF ve DOCTOR klinikteki tüm laboratuvar işlerini filtreleyerek listeler.
    """
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu uç noktaya erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    jobs = lab_service.get_lab_jobs_list(
        db=db,
        clinic_id=clinic_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status_filter=status_filter,
        overdue_only=overdue_only,
    )

    # Populate derived fields
    res = []
    for j in jobs:
        is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(j)
        j_dto = LabJobResponse.model_validate(j)
        j_dto.is_overdue = is_overdue
        j_dto.patient_status_text = patient_text
        res.append(j_dto)

    return res


@router.get("/lab-jobs/metrics", response_model=LabJobMetricsResponse)
def laboratuvar_isleri_metriklerini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    ADMIN, STAFF ve DOCTOR laboratuvar işleri özet operasyonel metriklerini alır.
    """
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu uç noktaya erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    return lab_service.get_lab_job_metrics(
        db=db,
        clinic_id=clinic_id,
    )


@router.patch("/lab-jobs/{job_id}/status", response_model=LabJobResponse)
def laboratuvar_isi_durumunu_guncelle(
    job_id: int,
    input_data: LabJobStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    ADMIN, STAFF ve DOCTOR laboratuvar işinin durumunu günceller (State Machine doğrulaması ile).
    """
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    job = lab_service.update_lab_job_status(
        db=db,
        clinic_id=clinic_id,
        job_id=job_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    is_overdue, patient_text = lab_service.calculate_lab_job_derived_properties(job)
    j_dto = LabJobResponse.model_validate(job)
    j_dto.is_overdue = is_overdue
    j_dto.patient_status_text = patient_text
    return j_dto
