from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_staff_or_admin, require_staff_doctor_or_admin, require_admin, get_user_clinic_id


from app.models.user import User
from app.models.inventory import InventoryCategory
from app.schemas.inventory import (
    InventoryItemCreateInput,
    InventoryItemUpdateInput,
    InventoryItemResponse,
    InventoryLotCreateInput,
    InventoryLotResponse,
    StockInInput,
    StockAdjustmentInput,
    StockWasteInput,
    StockMovementResponse,
    InventorySummaryResponse,
)
from app.services import inventory_service

router = APIRouter()


@router.get("/inventory/summary", response_model=InventorySummaryResponse)
def get_inventory_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return inventory_service.get_inventory_summary(db=db, clinic_id=get_user_clinic_id(current_user, db))


@router.get("/inventory/items", response_model=List[InventoryItemResponse])
def list_inventory_items(
    category: Optional[InventoryCategory] = None,
    search: Optional[str] = None,
    include_inactive: bool = Query(False, description="Pasif ürünleri de dahil et"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return inventory_service.list_inventory_items(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        category=category,
        search=search,
        is_active=None if include_inactive else True,
    )


@router.post("/inventory/items", response_model=InventoryItemResponse, status_code=status.HTTP_201_CREATED)
def create_inventory_item(
    payload: InventoryItemCreateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    item = inventory_service.create_inventory_item(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, input_data=payload
    )
    db.commit()
    db.refresh(item)
    return item


@router.get("/inventory/items/{id}", response_model=InventoryItemResponse)
def get_inventory_item(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return inventory_service.get_inventory_item(db=db, clinic_id=get_user_clinic_id(current_user, db), item_id=id)


@router.patch("/inventory/items/{id}", response_model=InventoryItemResponse)
def update_inventory_item(
    id: int,
    payload: InventoryItemUpdateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    item = inventory_service.update_inventory_item(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, item_id=id, input_data=payload
    )
    db.commit()
    db.refresh(item)
    return item


@router.post("/inventory/items/{id}/stock-in", response_model=StockMovementResponse)
def record_stock_in(
    id: int,
    payload: StockInInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    movement = inventory_service.record_stock_in(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, item_id=id, input_data=payload
    )
    db.commit()
    db.refresh(movement)
    return movement


@router.post("/inventory/items/{id}/adjust", response_model=StockMovementResponse)
def record_stock_adjustment(
    id: int,
    payload: StockAdjustmentInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    movement = inventory_service.record_stock_adjustment(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, item_id=id, input_data=payload
    )
    db.commit()
    db.refresh(movement)
    return movement


@router.post("/inventory/items/{id}/waste", response_model=StockMovementResponse)
def record_stock_waste(
    id: int,
    payload: StockWasteInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    movement = inventory_service.record_stock_waste(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, item_id=id, input_data=payload
    )
    db.commit()
    db.refresh(movement)
    return movement


@router.get("/inventory/lots", response_model=List[InventoryLotResponse])
def list_inventory_lots(
    inventory_item_id: Optional[int] = None,
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return inventory_service.list_inventory_lots(
        db=db,
        clinic_id=get_user_clinic_id(current_user, db),
        inventory_item_id=inventory_item_id,
        is_active=None if include_inactive else True,
    )


@router.post("/inventory/lots", response_model=InventoryLotResponse, status_code=status.HTTP_201_CREATED)
def create_inventory_lot(
    payload: InventoryLotCreateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    lot = inventory_service.create_inventory_lot(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, input_data=payload
    )
    db.commit()
    db.refresh(lot)
    return lot


@router.post("/inventory/lots/{id}/dispose", response_model=StockMovementResponse)
def dispose_expired_lot(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    movement = inventory_service.dispose_expired_lot(
        db=db, clinic_id=get_user_clinic_id(current_user, db), user=current_user, lot_id=id
    )
    db.commit()
    db.refresh(movement)
    return movement


@router.get("/inventory/movements", response_model=List[StockMovementResponse])
def list_stock_movements(
    inventory_item_id: Optional[int] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_doctor_or_admin),
):
    return inventory_service.get_stock_movements(
        db=db, clinic_id=get_user_clinic_id(current_user, db), inventory_item_id=inventory_item_id, limit=limit
    )
