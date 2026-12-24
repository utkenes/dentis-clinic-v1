from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin, require_staff_or_admin, require_staff_doctor_or_admin, get_user_clinic_id


from app.models.user import User
from app.schemas.treatment_room import (
    TreatmentRoomCreateInput,
    TreatmentRoomUpdateInput,
    TreatmentRoomResponse,
)
from app.services import treatment_room_service

router = APIRouter()


@router.get("/treatment-rooms", response_model=List[TreatmentRoomResponse])
def tedavi_odalari_listele(
    include_inactive: bool = Query(False, description="Pasif odaları da listele"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return treatment_room_service.get_treatment_rooms(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        include_inactive=include_inactive,
    )


@router.post("/treatment-rooms", response_model=TreatmentRoomResponse, status_code=status.HTTP_201_CREATED)
def yeni_tedavi_odasi_ekle(
    payload: TreatmentRoomCreateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return treatment_room_service.create_treatment_room(
        db=db,
        clinic_id=current_user.clinic_id,
        data=payload,
    )


@router.patch("/treatment-rooms/{id}", response_model=TreatmentRoomResponse)
def tedavi_odasi_guncelle(
    id: int,
    payload: TreatmentRoomUpdateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return treatment_room_service.update_treatment_room(
        db=db,
        clinic_id=current_user.clinic_id,
        room_id=id,
        data=payload,
    )
