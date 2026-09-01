import enum
from datetime import datetime, date
from typing import TYPE_CHECKING, Optional, List
from sqlalchemy import String, Text, DateTime, Date, ForeignKey, Boolean, Float, Enum as SQLEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.appointment import Appointment
    from app.models.clinical import ClinicalProcedure
    from app.models.user import User


class InventoryCategory(str, enum.Enum):
    ANESTHETIC = "ANESTHETIC"
    COMPOSITE = "COMPOSITE"
    BONDING = "BONDING"
    CEMENT = "CEMENT"
    IMPLANT_COMPONENT = "IMPLANT_COMPONENT"
    ENDODONTIC = "ENDODONTIC"
    DISPOSABLE = "DISPOSABLE"
    PPE = "PPE"
    IMPRESSION_MATERIAL = "IMPRESSION_MATERIAL"
    PROPHY = "PROPHY"
    SURGICAL = "SURGICAL"
    OTHER = "OTHER"


class InventoryUnit(str, enum.Enum):
    PIECE = "PIECE"
    BOX = "BOX"
    PACK = "PACK"
    ML = "ML"
    GRAM = "GRAM"
    CARTRIDGE = "CARTRIDGE"
    SYRINGE = "SYRINGE"
    BOTTLE = "BOTTLE"
    SET = "SET"
    OTHER = "OTHER"


class StockMovementType(str, enum.Enum):
    STOCK_IN = "STOCK_IN"
    USAGE = "USAGE"
    ADJUSTMENT_IN = "ADJUSTMENT_IN"
    ADJUSTMENT_OUT = "ADJUSTMENT_OUT"
    WASTE = "WASTE"
    EXPIRED = "EXPIRED"
    RETURN = "RETURN"


class InventoryItem(Base):
    """
    Clinic-scoped Material Inventory Catalog item.
    current_stock is a transactional cached balance derived from stock movements.
    """
    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    sku: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    category: Mapped[InventoryCategory] = mapped_column(
        SQLEnum(InventoryCategory, name="inventorycategory"),
        default=InventoryCategory.OTHER,
        nullable=False,
        index=True,
    )
    unit: Mapped[InventoryUnit] = mapped_column(
        SQLEnum(InventoryUnit, name="inventoryunit"),
        default=InventoryUnit.PIECE,
        nullable=False,
    )
    minimum_stock_level: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tracks_lot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tracks_expiration: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    lots: Mapped[List["InventoryLot"]] = relationship("InventoryLot", back_populates="inventory_item", cascade="all, delete-orphan")
    stock_movements: Mapped[List["StockMovement"]] = relationship("StockMovement", back_populates="inventory_item")


class InventoryLot(Base):
    """
    Lot / Batch record for an inventory item.
    current_stock is a transactional lot-level cached balance.
    """
    __tablename__ = "inventory_lots"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    expiration_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    current_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem", back_populates="lots")
    stock_movements: Mapped[List["StockMovement"]] = relationship("StockMovement", back_populates="lot")


class StockMovement(Base):
    """
    Audit ledger history for all stock changes.
    """
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inventory_lots.id", ondelete="SET NULL"), nullable=True, index=True)
    movement_type: Mapped[StockMovementType] = mapped_column(
        SQLEnum(StockMovementType, name="stockmovementtype"),
        nullable=False,
        index=True,
    )
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    procedure_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinical_procedures.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem", back_populates="stock_movements")
    lot: Mapped[Optional["InventoryLot"]] = relationship("InventoryLot", back_populates="stock_movements")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    procedure: Mapped[Optional["ClinicalProcedure"]] = relationship("ClinicalProcedure")
    created_by_user: Mapped[Optional["User"]] = relationship("User")


class ProcedureMaterialUsage(Base):
    """
    Clinical record of material consumed during a patient appointment/procedure.
    """
    __tablename__ = "procedure_material_usages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    procedure_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinical_procedures.id", ondelete="SET NULL"), nullable=True, index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inventory_lots.id", ondelete="SET NULL"), nullable=True, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    procedure: Mapped[Optional["ClinicalProcedure"]] = relationship("ClinicalProcedure")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem")
    lot: Mapped[Optional["InventoryLot"]] = relationship("InventoryLot")
    recorded_by_user: Mapped[Optional["User"]] = relationship("User")
