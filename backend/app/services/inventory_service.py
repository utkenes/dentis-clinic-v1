from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_, and_

from app.models.inventory import (
    InventoryItem,
    InventoryLot,
    StockMovement,
    StockMovementType,
    InventoryCategory,
    InventoryUnit,
)
from app.models.user import User
from app.schemas.inventory import (
    InventoryItemCreateInput,
    InventoryItemUpdateInput,
    InventoryLotCreateInput,
    StockInInput,
    StockAdjustmentInput,
    StockWasteInput,
)
from app.services.audit_service import log_audit


def check_and_notify_inventory_boundaries(db: Session, item: InventoryItem):
    """
    Stok seviyesi sınır geçişlerinde (low stock / out of stock) idempotent bildirim üretir.
    """
    from app.services import notification_service
    from app.models.notification import NotificationChannel
    from app.models.user import User, UserRole

    admin_users = (
        db.query(User)
        .filter(
            User.clinic_id == item.clinic_id,
            User.role.in_([UserRole.ADMIN, UserRole.STAFF, UserRole.CLINIC_OWNER]),
            User.is_active == True,
        )
        .all()
    )

    if item.current_stock == 0:
        event_key = f"inventory_item:{item.id}:out_of_stock"
        for user in admin_users:
            notification_service.bildirim_olustur(
                db=db,
                clinic_id=item.clinic_id,
                user_id=user.id,
                title="Stok Tükendi",
                body=f"'{item.name}' malzemesinin stoku tükendi.",
                event_key=event_key,
                channel=NotificationChannel.IN_APP.value,
            )
    elif item.minimum_stock_level is not None and item.current_stock <= item.minimum_stock_level:
        event_key = f"inventory_item:{item.id}:low_stock"
        for user in admin_users:
            notification_service.bildirim_olustur(
                db=db,
                clinic_id=item.clinic_id,
                user_id=user.id,
                title="Stok Seviyesi Azaldı",
                body=f"'{item.name}' malzemesi minimum stok seviyesinin altına düştü.",
                event_key=event_key,
                channel=NotificationChannel.IN_APP.value,
            )



def list_inventory_items(
    db: Session,
    clinic_id: int,
    category: Optional[InventoryCategory] = None,
    search: Optional[str] = None,
    is_active: Optional[bool] = True,
) -> List[InventoryItem]:
    query = db.query(InventoryItem).filter(InventoryItem.clinic_id == clinic_id)
    if is_active is not None:
        query = query.filter(InventoryItem.is_active == is_active)
    if category:
        query = query.filter(InventoryItem.category == category)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                InventoryItem.name.ilike(term),
                InventoryItem.sku.ilike(term),
                InventoryItem.notes.ilike(term),
            )
        )
    return query.order_by(InventoryItem.name.asc()).all()


def get_inventory_item(db: Session, clinic_id: int, item_id: int) -> InventoryItem:
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == item_id)
        .first()
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stok kalemi bulunamadı veya yetkiniz yok.",
        )
    return item


def create_inventory_item(
    db: Session, clinic_id: int, user: User, input_data: InventoryItemCreateInput
) -> InventoryItem:
    item = InventoryItem(
        clinic_id=clinic_id,
        name=input_data.name.strip(),
        sku=input_data.sku.strip() if input_data.sku else None,
        category=input_data.category,
        unit=input_data.unit,
        minimum_stock_level=input_data.minimum_stock_level,
        current_stock=0.0,
        tracks_lot=input_data.tracks_lot,
        tracks_expiration=input_data.tracks_expiration,
        is_active=True,
        notes=input_data.notes,
    )
    db.add(item)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="INVENTORY_ITEM_CREATED",
        entity_type="InventoryItem",
        entity_id=item.id,
        new_values={"name": item.name, "category": item.category.value, "unit": item.unit.value},
    )
    return item


def update_inventory_item(
    db: Session, clinic_id: int, user: User, item_id: int, input_data: InventoryItemUpdateInput
) -> InventoryItem:
    item = get_inventory_item(db, clinic_id, item_id)
    old_vals = {"name": item.name, "is_active": item.is_active, "min_stock": item.minimum_stock_level}

    if input_data.name is not None:
        item.name = input_data.name.strip()
    if input_data.sku is not None:
        item.sku = input_data.sku.strip() if input_data.sku else None
    if input_data.category is not None:
        item.category = input_data.category
    if input_data.unit is not None:
        item.unit = input_data.unit
    if input_data.minimum_stock_level is not None:
        item.minimum_stock_level = input_data.minimum_stock_level
    if input_data.tracks_lot is not None:
        item.tracks_lot = input_data.tracks_lot
    if input_data.tracks_expiration is not None:
        item.tracks_expiration = input_data.tracks_expiration
    if input_data.is_active is not None:
        item.is_active = input_data.is_active
    if input_data.notes is not None:
        item.notes = input_data.notes

    db.flush()

    action = "INVENTORY_ITEM_DEACTIVATED" if (input_data.is_active is False) else "INVENTORY_ITEM_UPDATED"
    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action=action,
        entity_type="InventoryItem",
        entity_id=item.id,
        old_values=old_vals,
        new_values={"name": item.name, "is_active": item.is_active},
    )
    return item


def list_inventory_lots(
    db: Session,
    clinic_id: int,
    inventory_item_id: Optional[int] = None,
    is_active: Optional[bool] = True,
) -> List[InventoryLot]:
    query = db.query(InventoryLot).filter(InventoryLot.clinic_id == clinic_id)
    if is_active is not None:
        query = query.filter(InventoryLot.is_active == is_active)
    if inventory_item_id:
        query = query.filter(InventoryLot.inventory_item_id == inventory_item_id)

    # FEFO Ordering: expiration_date ASC (nulls last)
    return query.order_by(InventoryLot.expiration_date.asc().nullslast(), InventoryLot.id.asc()).all()


def create_inventory_lot(
    db: Session, clinic_id: int, user: User, input_data: InventoryLotCreateInput
) -> InventoryLot:
    item = get_inventory_item(db, clinic_id, input_data.inventory_item_id)

    # Rule: If item tracks_expiration = True, expiration_date is mandatory!
    if item.tracks_expiration and not input_data.expiration_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu malzeme için son kullanma tarihi takibi zorunludur. Lütfen son kullanma tarihi girin.",
        )

    lot = InventoryLot(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_number=input_data.lot_number.strip(),
        expiration_date=input_data.expiration_date,
        received_at=input_data.received_at or datetime.now(),
        current_stock=0.0,
        is_active=True,
        notes=input_data.notes,
    )
    db.add(lot)
    db.flush()

    if input_data.initial_stock > 0:
        lot.current_stock += input_data.initial_stock
        item.current_stock += input_data.initial_stock
        movement = StockMovement(
            clinic_id=clinic_id,
            inventory_item_id=item.id,
            lot_id=lot.id,
            movement_type=StockMovementType.STOCK_IN,
            quantity=input_data.initial_stock,
            reason=f"Lot başlangıç stoğu: {lot.lot_number}",
            created_by_user_id=user.id,
        )
        db.add(movement)
        db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="INVENTORY_LOT_CREATED",
        entity_type="InventoryLot",
        entity_id=lot.id,
        new_values={"lot_number": lot.lot_number, "item_id": item.id, "initial_stock": input_data.initial_stock},
    )
    return lot


def record_stock_in(
    db: Session, clinic_id: int, user: User, item_id: int, input_data: StockInInput
) -> StockMovement:
    if input_data.quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stok giriş miktarı 0'dan büyük olmalıdır.")

    # Lock row for transaction safety
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == item_id)
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stok kalemi bulunamadı.")

    target_lot: Optional[InventoryLot] = None
    if input_data.lot_id:
        target_lot = (
            db.query(InventoryLot)
            .filter(InventoryLot.clinic_id == clinic_id, InventoryLot.id == input_data.lot_id, InventoryLot.inventory_item_id == item_id)
            .with_for_update()
            .first()
        )
        if not target_lot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Geçersiz veya farklı bir malzemeye ait lot.")
    elif input_data.lot_number:
        # Create or find existing lot with lot_number
        target_lot = (
            db.query(InventoryLot)
            .filter(InventoryLot.clinic_id == clinic_id, InventoryLot.inventory_item_id == item_id, InventoryLot.lot_number == input_data.lot_number.strip())
            .with_for_update()
            .first()
        )
        if not target_lot:
            if item.tracks_expiration and not input_data.expiration_date:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Bu malzeme için son kullanma tarihi takibi zorunludur.",
                )
            target_lot = InventoryLot(
                clinic_id=clinic_id,
                inventory_item_id=item.id,
                lot_number=input_data.lot_number.strip(),
                expiration_date=input_data.expiration_date,
                received_at=datetime.now(),
                current_stock=0.0,
                is_active=True,
            )
            db.add(target_lot)
            db.flush()

    item.current_stock += input_data.quantity
    if target_lot:
        target_lot.current_stock += input_data.quantity

    movement = StockMovement(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_id=target_lot.id if target_lot else None,
        movement_type=StockMovementType.STOCK_IN,
        quantity=input_data.quantity,
        reason=input_data.reason or "Stok Girişi",
        created_by_user_id=user.id,
    )
    db.add(movement)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STOCK_MOVEMENT_CREATED",
        entity_type="StockMovement",
        entity_id=movement.id,
        new_values={"item_id": item.id, "type": "STOCK_IN", "quantity": input_data.quantity},
    )
    return movement


def record_stock_adjustment(
    db: Session, clinic_id: int, user: User, item_id: int, input_data: StockAdjustmentInput
) -> StockMovement:
    if input_data.quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Düzeltme miktarı 0'dan büyük olmalıdır.")

    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == item_id)
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stok kalemi bulunamadı.")

    target_lot: Optional[InventoryLot] = None
    if input_data.lot_id:
        target_lot = (
            db.query(InventoryLot)
            .filter(InventoryLot.clinic_id == clinic_id, InventoryLot.id == input_data.lot_id, InventoryLot.inventory_item_id == item_id)
            .with_for_update()
            .first()
        )
        if not target_lot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Geçersiz lot.")

    if input_data.direction.upper() == "OUT":
        if item.current_stock < input_data.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Yetersiz stok. Mevcut toplam stok: {item.current_stock}, istenen düşüş: {input_data.quantity}",
            )
        if target_lot and target_lot.current_stock < input_data.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Seçilen lot için yetersiz stok. Lot bakiyesi: {target_lot.current_stock}, istenen: {input_data.quantity}",
            )
        item.current_stock -= input_data.quantity
        if target_lot:
            target_lot.current_stock -= input_data.quantity
        m_type = StockMovementType.ADJUSTMENT_OUT
    else:
        item.current_stock += input_data.quantity
        if target_lot:
            target_lot.current_stock += input_data.quantity
        m_type = StockMovementType.ADJUSTMENT_IN

    movement = StockMovement(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_id=target_lot.id if target_lot else None,
        movement_type=m_type,
        quantity=input_data.quantity,
        reason=input_data.reason or f"Stok Düzeltme ({input_data.direction})",
        created_by_user_id=user.id,
    )
    db.add(movement)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STOCK_MOVEMENT_CREATED",
        entity_type="StockMovement",
        entity_id=movement.id,
        new_values={"item_id": item.id, "type": m_type.value, "quantity": input_data.quantity},
    )
    check_and_notify_inventory_boundaries(db, item)
    return movement



def record_stock_waste(
    db: Session, clinic_id: int, user: User, item_id: int, input_data: StockWasteInput
) -> StockMovement:
    if input_data.quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fire miktarı 0'dan büyük olmalıdır.")

    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == item_id)
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stok kalemi bulunamadı.")

    target_lot: Optional[InventoryLot] = None
    if input_data.lot_id:
        target_lot = (
            db.query(InventoryLot)
            .filter(InventoryLot.clinic_id == clinic_id, InventoryLot.id == input_data.lot_id, InventoryLot.inventory_item_id == item_id)
            .with_for_update()
            .first()
        )
        if not target_lot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Geçersiz lot.")

    if item.current_stock < input_data.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Yetersiz stok. Mevcut toplam stok: {item.current_stock}, düşülmek istenen fire: {input_data.quantity}",
        )
    if target_lot and target_lot.current_stock < input_data.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Seçilen lot için yetersiz stok. Lot bakiyesi: {target_lot.current_stock}, istenen fire: {input_data.quantity}",
        )

    item.current_stock -= input_data.quantity
    if target_lot:
        target_lot.current_stock -= input_data.quantity

    movement = StockMovement(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_id=target_lot.id if target_lot else None,
        movement_type=StockMovementType.WASTE,
        quantity=input_data.quantity,
        reason=input_data.reason or "Fire/Zayiat İmhası",
        created_by_user_id=user.id,
    )
    db.add(movement)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STOCK_MOVEMENT_CREATED",
        entity_type="StockMovement",
        entity_id=movement.id,
        new_values={"item_id": item.id, "type": "WASTE", "quantity": input_data.quantity},
    )
    check_and_notify_inventory_boundaries(db, item)
    return movement



def dispose_expired_lot(
    db: Session, clinic_id: int, user: User, lot_id: int
) -> StockMovement:
    """
    Dedicated action to dispose an expired lot.
    Zeros out remaining lot stock, reduces item stock, creates EXPIRED stock movement, and sets lot inactive.
    """
    lot = (
        db.query(InventoryLot)
        .filter(InventoryLot.clinic_id == clinic_id, InventoryLot.id == lot_id)
        .with_for_update()
        .first()
    )
    if not lot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lot bulunamadı.")

    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.clinic_id == clinic_id, InventoryItem.id == lot.inventory_item_id)
        .with_for_update()
        .first()
    )

    remaining_qty = lot.current_stock
    if remaining_qty > 0:
        item.current_stock = max(0.0, item.current_stock - remaining_qty)
        lot.current_stock = 0.0

    lot.is_active = False

    movement = StockMovement(
        clinic_id=clinic_id,
        inventory_item_id=item.id,
        lot_id=lot.id,
        movement_type=StockMovementType.EXPIRED,
        quantity=remaining_qty if remaining_qty > 0 else 0.0,
        reason=f"Süresi dolmuş lot imha edildi ({lot.lot_number})",
        created_by_user_id=user.id,
    )
    db.add(movement)
    db.flush()

    log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=user,
        action="STOCK_MOVEMENT_CREATED",
        entity_type="StockMovement",
        entity_id=movement.id,
        new_values={"lot_id": lot.id, "type": "EXPIRED", "quantity": remaining_qty},
    )
    return movement


def get_stock_movements(
    db: Session, clinic_id: int, inventory_item_id: Optional[int] = None, limit: int = 50
) -> List[StockMovement]:
    query = db.query(StockMovement).filter(StockMovement.clinic_id == clinic_id)
    if inventory_item_id:
        query = query.filter(StockMovement.inventory_item_id == inventory_item_id)
    return query.order_by(StockMovement.created_at.desc()).limit(limit).all()


def get_inventory_summary(db: Session, clinic_id: int) -> Dict[str, Any]:
    today = date.today()
    in_30_days = today + timedelta(days=30)

    items = db.query(InventoryItem).filter(InventoryItem.clinic_id == clinic_id, InventoryItem.is_active == True).all()

    total_active = len(items)
    low_stock = 0
    out_of_stock = 0

    for item in items:
        if item.current_stock <= 0:
            out_of_stock += 1
        elif item.minimum_stock_level is not None and item.current_stock <= item.minimum_stock_level:
            low_stock += 1

    lots = db.query(InventoryLot).filter(InventoryLot.clinic_id == clinic_id, InventoryLot.is_active == True).all()

    expiring_soon = 0
    expired = 0

    for lot in lots:
        if lot.expiration_date:
            if lot.expiration_date < today:
                if lot.current_stock > 0:
                    expired += 1
            elif today <= lot.expiration_date <= in_30_days:
                if lot.current_stock > 0:
                    expiring_soon += 1

    recent = get_stock_movements(db, clinic_id, limit=10)

    return {
        "total_active_items": total_active,
        "low_stock_count": low_stock,
        "out_of_stock_count": out_of_stock,
        "expiring_within_30_days_count": expiring_soon,
        "expired_lots_count": expired,
        "recent_movements": recent,
    }
