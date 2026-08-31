from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir, mevcut_kullaniciyi_getir
from app.models.doctor import Doctor
from app.models.user import User
from app.models.recall_task import RecallStatus
from app.schemas.recall_task import (
    RecallCreateInput,
    RecallStatusUpdateInput,
    RecallResponse,
)
from app.services import recall_service

router = APIRouter()


@router.get("/recalls", response_model=List[RecallResponse])
def doktor_recalls_listele(
    patient_id: Optional[int] = Query(None),
    status_filter: Optional[RecallStatus] = Query(None),
    due_today: bool = Query(False),
    overdue_only: bool = Query(False),
    next_7_days: bool = Query(False),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    recalls = recall_service.list_recalls(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        doctor_id=mevcut_doktor.id,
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


@router.post("/patients/{patient_id}/recalls", response_model=RecallResponse, status_code=status.HTTP_201_CREATED)
def hasta_recall_olustur(
    patient_id: int,
    input_data: RecallCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    input_data.patient_id = patient_id
    recall = recall_service.create_recall(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
        doctor=mevcut_doktor,
    )
    dto = RecallResponse.model_validate(recall)
    dto.is_overdue = recall_service.calculate_recall_derived_properties(recall)
    return dto


@router.patch("/recalls/{recall_id}/status", response_model=RecallResponse)
def doktor_recall_durumu_guncelle(
    recall_id: int,
    input_data: RecallStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    recall = recall_service.update_recall_status(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        recall_id=recall_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )
    dto = RecallResponse.model_validate(recall)
    dto.is_overdue = recall_service.calculate_recall_derived_properties(recall)
    return dto
