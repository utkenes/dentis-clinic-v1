from datetime import datetime, date
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.inventory import InventoryCategory, InventoryUnit, StockMovementType


class InventoryItemCreateInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    sku: Optional[str] = Field(None, max_length=100)
    category: InventoryCategory = InventoryCategory.OTHER
    unit: InventoryUnit = InventoryUnit.PIECE
    minimum_stock_level: Optional[float] = Field(None, ge=0)
    tracks_lot: bool = False
    tracks_expiration: bool = False
    notes: Optional[str] = None


class InventoryItemUpdateInput(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    sku: Optional[str] = Field(None, max_length=100)
    category: Optional[InventoryCategory] = None
    unit: Optional[InventoryUnit] = None
    minimum_stock_level: Optional[float] = Field(None, ge=0)
    tracks_lot: Optional[bool] = None
    tracks_expiration: Optional[bool] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class InventoryLotCreateInput(BaseModel):
    inventory_item_id: int
    lot_number: str = Field(..., min_length=1, max_length=100)
    expiration_date: Optional[date] = None
    received_at: Optional[datetime] = None
    initial_stock: float = Field(0.0, ge=0)
    notes: Optional[str] = None


class InventoryLotResponse(BaseModel):
    id: int
    clinic_id: int
    inventory_item_id: int
    lot_number: str
    expiration_date: Optional[date] = None
    received_at: Optional[datetime] = None
    current_stock: float
    is_active: bool
    is_expired: bool = False
    expires_within_30_days: bool = False
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InventoryItemResponse(BaseModel):
    id: int
    clinic_id: int
    name: str
    sku: Optional[str] = None
    category: InventoryCategory
    unit: InventoryUnit
    minimum_stock_level: Optional[float] = None
    current_stock: float
    tracks_lot: bool
    tracks_expiration: bool
    is_active: bool
    is_low_stock: bool = False
    is_out_of_stock: bool = False
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    lots: List[InventoryLotResponse] = []

    model_config = ConfigDict(from_attributes=True)


class StockInInput(BaseModel):
    quantity: float = Field(..., gt=0)
    lot_id: Optional[int] = None
    lot_number: Optional[str] = None
    expiration_date: Optional[date] = None
    reason: Optional[str] = None


class StockAdjustmentInput(BaseModel):
    quantity: float = Field(..., gt=0)
    direction: str = Field(..., pattern="^(IN|OUT)$")
    lot_id: Optional[int] = None
    reason: Optional[str] = None


class StockWasteInput(BaseModel):
    quantity: float = Field(..., gt=0)
    lot_id: Optional[int] = None
    reason: Optional[str] = None


class StockMovementResponse(BaseModel):
    id: int
    clinic_id: int
    inventory_item_id: int
    inventory_item_name: Optional[str] = None
    lot_id: Optional[int] = None
    lot_number: Optional[str] = None
    movement_type: StockMovementType
    quantity: float
    reason: Optional[str] = None
    appointment_id: Optional[int] = None
    procedure_id: Optional[int] = None
    created_by_user_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProcedureMaterialUsageCreateInput(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    procedure_id: Optional[int] = None
    inventory_item_id: int
    lot_id: Optional[int] = None
    quantity: float = Field(..., gt=0)


class ProcedureMaterialUsageResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    appointment_id: Optional[int] = None
    procedure_id: Optional[int] = None
    inventory_item_id: int
    inventory_item_name: Optional[str] = None
    inventory_unit: Optional[InventoryUnit] = None
    lot_id: Optional[int] = None
    lot_number: Optional[str] = None
    quantity: float
    recorded_by_user_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InventorySummaryResponse(BaseModel):
    total_active_items: int = 0
    low_stock_count: int = 0
    out_of_stock_count: int = 0
    expiring_within_30_days_count: int = 0
    expired_lots_count: int = 0
    recent_movements: List[StockMovementResponse] = []
