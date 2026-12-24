from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, get_user_clinic_id
from app.models.user import User, UserRole
from app.models.recall_task import TaskStatus
from app.schemas.recall_task import (
    ClinicalTaskCreateInput,
    ClinicalTaskStatusUpdateInput,
    ClinicalTaskResponse,
)
from app.services import task_service

router = APIRouter()


@router.get("/tasks", response_model=List[ClinicalTaskResponse])
def admin_tasks_listele(
    assigned_user_id: Optional[int] = Query(None),
    doctor_id: Optional[int] = Query(None),
    patient_id: Optional[int] = Query(None),
    status_filter: Optional[TaskStatus] = Query(None),
    open_only: bool = Query(False),
    overdue_only: bool = Query(False),
    high_priority_only: bool = Query(False),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu uç noktaya erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    tasks = task_service.list_clinical_tasks(
        db=db,
        clinic_id=clinic_id,
        assigned_user_id=assigned_user_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status_filter=status_filter,
        open_only=open_only,
        overdue_only=overdue_only,
        high_priority_only=high_priority_only,
    )
    res = []
    for t in tasks:
        dto = ClinicalTaskResponse.model_validate(t)
        dto.is_overdue = task_service.calculate_task_derived_properties(t)
        res.append(dto)
    return res


@router.post("/tasks", response_model=ClinicalTaskResponse, status_code=status.HTTP_201_CREATED)
def admin_task_olustur(
    input_data: ClinicalTaskCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    task = task_service.create_clinical_task(
        db=db,
        clinic_id=clinic_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    dto = ClinicalTaskResponse.model_validate(task)
    dto.is_overdue = task_service.calculate_task_derived_properties(task)
    return dto


@router.patch("/tasks/{task_id}/status", response_model=ClinicalTaskResponse)
def admin_task_durumu_guncelle(
    task_id: int,
    input_data: ClinicalTaskStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    task = task_service.update_clinical_task_status(
        db=db,
        clinic_id=clinic_id,
        task_id=task_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    dto = ClinicalTaskResponse.model_validate(task)
    dto.is_overdue = task_service.calculate_task_derived_properties(task)
    return dto
