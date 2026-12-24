from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir, get_user_clinic_id
from app.models.user import User, UserRole
from app.models.recall_task import RecallStatus
from app.schemas.recall_task import (
    RecallStatusUpdateInput,
    RecallResponse,
)
from app.services import recall_service

router = APIRouter()


@router.get("/recalls", response_model=List[RecallResponse])
def admin_recalls_listele(
    doctor_id: Optional[int] = Query(None),
    patient_id: Optional[int] = Query(None),
    status_filter: Optional[RecallStatus] = Query(None),
    due_today: bool = Query(False),
    overdue_only: bool = Query(False),
    next_7_days: bool = Query(False),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu uç noktaya erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    recalls = recall_service.list_recalls(
        db=db,
        clinic_id=clinic_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status_filter=status_filter,
        due_today=due_today,
        overdue_only=overdue_only,
        next_7_days=next_7_days,
    )
    res = []
    for r in recalls:
        dto = RecallResponse.model_validate(r)
        dto.is_overdue = recall_service.calculate_recall_derived_properties(r)
        res.append(dto)
    return res


@router.patch("/recalls/{recall_id}/status", response_model=RecallResponse)
def admin_recall_durumu_guncelle(
    recall_id: int,
    input_data: RecallStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    if mevcut_kullanici.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER, UserRole.DOCTOR):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Erişim yetkiniz yok.")

    clinic_id = get_user_clinic_id(mevcut_kullanici, db)
    recall = recall_service.update_recall_status(
        db=db,
        clinic_id=clinic_id,
        recall_id=recall_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    dto = RecallResponse.model_validate(recall)
    dto.is_overdue = recall_service.calculate_recall_derived_properties(recall)
    return dto
