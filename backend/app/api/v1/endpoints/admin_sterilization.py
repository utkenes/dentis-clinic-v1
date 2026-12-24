from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_staff_or_admin, require_staff_doctor_or_admin, get_user_clinic_id


from app.models.user import User
from app.models.sterilization import InstrumentSetStatus, SterilizationCycleStatus
from app.schemas.sterilization import (
    InstrumentSetCreateInput,
    InstrumentSetUpdateInput,
    InstrumentSetResponse,
    SterilizationCycleCreateInput,
    SterilizationCycleResponse,
    SterilizationSummaryResponse,
)
from app.services import sterilization_service

router = APIRouter()


@router.get("/sterilization/summary", response_model=SterilizationSummaryResponse)
def get_sterilization_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return sterilization_service.get_sterilization_summary(db=db, clinic_id=get_user_clinic_id(current_user, db))


@router.get("/instrument-sets", response_model=List[InstrumentSetResponse])
def list_instrument_sets(
    status_filter: Optional[InstrumentSetStatus] = Query(None, alias="status"),
    search: Optional[str] = None,
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return sterilization_service.list_instrument_sets(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        status_filter=status_filter,
        search=search,
        is_active=None if include_inactive else True,
    )


@router.post("/instrument-sets", response_model=InstrumentSetResponse, status_code=status.HTTP_201_CREATED)
def create_instrument_set(
    payload: InstrumentSetCreateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    set_obj = sterilization_service.create_instrument_set(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, input_data=payload
    )
    db.commit()
    db.refresh(set_obj)
    return set_obj


@router.get("/instrument-sets/{id}", response_model=InstrumentSetResponse)
def get_instrument_set(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return sterilization_service.get_instrument_set(db=db, clinic_id=get_user_clinic_id(current_user, db), set_id=id)


@router.patch("/instrument-sets/{id}", response_model=InstrumentSetResponse)
def update_instrument_set(
    id: int,
    payload: InstrumentSetUpdateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    set_obj = sterilization_service.update_instrument_set(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, set_id=id, input_data=payload
    )
    db.commit()
    db.refresh(set_obj)
    return set_obj


@router.get("/sterilization/cycles", response_model=List[SterilizationCycleResponse])
def list_sterilization_cycles(
    status_filter: Optional[SterilizationCycleStatus] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return sterilization_service.list_sterilization_cycles(
        db=db, clinic_id=get_user_clinic_id(current_user, db), status_filter=status_filter
    )


@router.post("/sterilization/cycles", response_model=SterilizationCycleResponse, status_code=status.HTTP_201_CREATED)
def create_sterilization_cycle(
    payload: SterilizationCycleCreateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    cycle = sterilization_service.create_sterilization_cycle(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, input_data=payload
    )
    db.commit()
    db.refresh(cycle)
    return cycle


@router.get("/sterilization/cycles/{id}", response_model=SterilizationCycleResponse)
def get_sterilization_cycle(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return sterilization_service.get_sterilization_cycle(db=db, clinic_id=get_user_clinic_id(current_user, db), cycle_id=id)


@router.post("/sterilization/cycles/{id}/items/{set_id}", response_model=SterilizationCycleResponse)
def add_set_to_cycle(
    id: int,
    set_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    sterilization_service.add_set_to_cycle(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, cycle_id=id, set_id=set_id
    )
    db.commit()
    cycle = sterilization_service.get_sterilization_cycle(db=db, clinic_id=get_user_clinic_id(current_user, db), cycle_id=id)
    return cycle


@router.delete("/sterilization/cycles/{id}/items/{set_id}", response_model=SterilizationCycleResponse)
def remove_set_from_cycle(
    id: int,
    set_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    sterilization_service.remove_set_from_cycle(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, cycle_id=id, set_id=set_id
    )
    db.commit()
    cycle = sterilization_service.get_sterilization_cycle(db=db, clinic_id=get_user_clinic_id(current_user, db), cycle_id=id)
    return cycle


@router.patch("/sterilization/cycles/{id}/start", response_model=SterilizationCycleResponse)
def start_sterilization_cycle(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    cycle = sterilization_service.start_sterilization_cycle(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, cycle_id=id
    )
    db.commit()
    db.refresh(cycle)
    return cycle


@router.patch("/sterilization/cycles/{id}/complete", response_model=SterilizationCycleResponse)
def complete_sterilization_cycle(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    cycle = sterilization_service.complete_sterilization_cycle(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, cycle_id=id
    )
    db.commit()
    db.refresh(cycle)
    return cycle


@router.patch("/sterilization/cycles/{id}/fail", response_model=SterilizationCycleResponse)
def fail_sterilization_cycle(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    cycle = sterilization_service.fail_sterilization_cycle(
        db=db, clinic_id=current_user.clinic_id, user=current_user, cycle_id=id
    )
    db.commit()
    db.refresh(cycle)
    return cycle
