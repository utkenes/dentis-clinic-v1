from datetime import date, datetime
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.inventory import (
    InventoryItem,
    InventoryLot,
    StockMovement,
    StockMovementType,
    ProcedureMaterialUsage,
)
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.clinical import ClinicalProcedure
from app.models.user import User
from app.schemas.inventory import ProcedureMaterialUsageCreateInput
from app.services.audit_service import log_audit


def record_procedure_material_usage(
    db: Session,
    clinic_id: int,
    user: User,
    input_data: ProcedureMaterialUsageCreateInput,
) -> ProcedureMaterialUsage:
    if input_data.quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Kullanım miktarı 0'dan büyük olmalıdır."
        )

    # 1. Validate Patient clinic scope
    patient = (
        db.query(Patient)
        .filter(Patient.id == input_data.patient_id, Patient.clinic_id == clinic_id)
        .first()
    )
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı veya klinik uyumsuz.")

    # 2. Validate Appointment if provided
    if input_data.appointment_id:
        appointment = (
            db.query(Appointment)
            .filter(Appointment.id == input_data.appointment_id, Appointment.clinic_id == clinic_id)
            .first()
        )
        if not appointment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı veya klinik uyumsuz.")
        if appointment.patient_id != patient.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Randevu belirtilen hastaya ait değil.")

    # 3. Validate Procedure if provided
    if input_data.procedure_id:
        procedure = (
            db.query(ClinicalProcedure)
            .filter(ClinicalProcedure.id == input_data.procedure_id, ClinicalProcedure.clinic_id == clinic_id)
            .first()
        )
        if not procedure:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klinik işlem bulunamadı.")
        if procedure.patient_id != patient.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Klinik işlem belirtilen hastaya ait değil.")

    # 4. Lock & Validate InventoryItem
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == input_data.inventory_item_id)
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stok kalemi bulunamadı.")

    if not item.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pasif malzemeler için stok kullanımı kaydedilemez.")

    # Invariant: If item tracks_lot == True, lot_id is mandatory!
    if item.tracks_lot and not input_data.lot_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{item.name}' malzemesi lot takiplidir. Kullanım kaydı için lot seçimi zorunludur.",
        )

    # 5. Lock & Validate Lot if provided
    target_lot: Optional[InventoryLot] = None
    if input_data.lot_id:
        target_lot = (
            db.query(InventoryLot)
            .filter(
                InventoryLot.clinic_id == clinic_id,
                InventoryLot.id == input_data.lot_id,
                InventoryLot.inventory_item_id == item.id,
            )
            .with_for_update()
            .first()
        )
        if not target_lot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seçilen lot bulunamadı veya malzemeyle eşleşmiyor.")

        if not target_lot.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Seçilen lot pasif durumdadır.")

        # Reject Expired Lot
        if target_lot.expiration_date and target_lot.expiration_date < date.today():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Süresi dolmuş lot ({target_lot.lot_number} - {target_lot.expiration_date}) hasta tedavisinde kullanılamaz.",
            )

        # Lot-level stock check
        if target_lot.current_stock < input_data.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Seçilen lot stoğu yetersiz. Lot bakiyesi: {target_lot.current_stock}, İstenen: {input_data.quantity}",
            )

    # Total item stock check
    if item.current_stock < input_data.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Yetersiz stok. Toplam malzeme stoğu: {item.current_stock}, İstenen: {input_data.quantity}",
        )

    # 6. Mutate stock balances & add ledger records atomically
    item.current_stock -= input_data.quantity
    if target_lot:
        target_lot.current_stock -= input_data.quantity

    movement = StockMovement(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_id=target_lot.id if target_lot else None,
        movement_type=StockMovementType.USAGE,
        quantity=input_data.quantity,
        reason=f"Hasta tedavisinde malzeme kullanımı (Hasta #{patient.id})",
        appointment_id=input_data.appointment_id,
        procedure_id=input_data.procedure_id,
        created_by_user_id=user.id,
    )
    db.add(movement)
    db.flush()

    usage = ProcedureMaterialUsage(
        clinic_id=clinic_id,
        patient_id=patient.id,
        appointment_id=input_data.appointment_id,
        procedure_id=input_data.procedure_id,
        inventory_item_id=item.id,
        lot_id=target_lot.id if target_lot else None,
        quantity=input_data.quantity,
        recorded_by_user_id=user.id,
    )
    db.add(usage)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="MATERIAL_USAGE_RECORDED",
        entity_type="ProcedureMaterialUsage",
        entity_id=usage.id,
        new_values={
            "patient_id": patient.id,
            "appointment_id": input_data.appointment_id,
            "item_id": item.id,
            "lot_id": target_lot.id if target_lot else None,
            "quantity": input_data.quantity,
        },
    )
    return usage


def get_appointment_material_usages(
    db: Session, clinic_id: int, appointment_id: int
) -> List[ProcedureMaterialUsage]:
    return (
        db.query(ProcedureMaterialUsage)
        .filter(
            ProcedureMaterialUsage.clinic_id == clinic_id,
            ProcedureMaterialUsage.appointment_id == appointment_id,
        )
        .order_by(ProcedureMaterialUsage.created_at.asc())
        .all()
    )


def get_patient_material_usages(
    db: Session, clinic_id: int, patient_id: int
) -> List[ProcedureMaterialUsage]:
    return (
        db.query(ProcedureMaterialUsage)
        .filter(
            ProcedureMaterialUsage.clinic_id == clinic_id,
            ProcedureMaterialUsage.patient_id == patient_id,
        )
        .order_by(ProcedureMaterialUsage.created_at.desc())
        .all()
    )
