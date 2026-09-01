from typing import List, Optional
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_doctor
from app.models.doctor import Doctor
from app.models.sterilization import InstrumentSetStatus
from app.schemas.inventory import (
    ProcedureMaterialUsageCreateInput,
    ProcedureMaterialUsageResponse,
    InventoryItemResponse,
)
from app.schemas.sterilization import (
    InstrumentSetUsageCreateInput,
    InstrumentSetUsageResponse,
    InstrumentSetResponse,
)
from app.services import (
    inventory_service,
    material_usage_service,
    sterilization_service,
)

router = APIRouter()


@router.get("/available-materials", response_model=List[InventoryItemResponse])
def list_available_materials(
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    return inventory_service.list_inventory_items(
        db=db, clinic_id=current_doctor.clinic_id, is_active=True
    )


@router.get("/available-sterile-sets", response_model=List[InstrumentSetResponse])
def list_available_sterile_sets(
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    return sterilization_service.list_instrument_sets(
        db=db, clinic_id=current_doctor.clinic_id, status_filter=InstrumentSetStatus.STERILE_READY, is_active=True
    )


@router.post("/appointments/{id}/material-usage", response_model=ProcedureMaterialUsageResponse, status_code=status.HTTP_201_CREATED)
def record_appointment_material_usage(
    id: int,
    payload: ProcedureMaterialUsageCreateInput,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    payload.appointment_id = id
    usage = material_usage_service.record_procedure_material_usage(
        db=db, clinic_id=current_doctor.clinic_id, user=current_doctor.user, input_data=payload
    )
    db.commit()
    db.refresh(usage)
    return usage


@router.get("/appointments/{id}/material-usage", response_model=List[ProcedureMaterialUsageResponse])
def get_appointment_material_usage(
    id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    return material_usage_service.get_appointment_material_usages(
        db=db, clinic_id=current_doctor.clinic_id, appointment_id=id
    )


@router.post("/appointments/{id}/instrument-set", response_model=InstrumentSetUsageResponse, status_code=status.HTTP_201_CREATED)
def assign_instrument_set_to_appointment(
    id: int,
    payload: InstrumentSetUsageCreateInput,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    payload.appointment_id = id
    usage = sterilization_service.assign_instrument_set_to_appointment(
        db=db, clinic_id=current_doctor.clinic_id, user=current_doctor.user, input_data=payload
    )
    db.commit()
    db.refresh(usage)
    return usage


@router.get("/appointments/{id}/instrument-set", response_model=List[InstrumentSetUsageResponse])
def get_appointment_instrument_sets(
    id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    return sterilization_service.get_appointment_instrument_sets(
        db=db, clinic_id=current_doctor.clinic_id, appointment_id=id
    )


@router.patch("/appointments/{id}/instrument-set/{usage_id}/complete", response_model=InstrumentSetUsageResponse)
def complete_instrument_set_usage(
    id: int,
    usage_id: int,
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(require_doctor),
):
    usage = sterilization_service.complete_instrument_set_usage(
        db=db, clinic_id=current_doctor.clinic_id, user=current_doctor.user, usage_id=usage_id
    )
    db.commit()
    db.refresh(usage)
    return usage
