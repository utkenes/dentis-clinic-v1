from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.treatment_room import TreatmentRoom
from app.schemas.treatment_room import TreatmentRoomCreateInput, TreatmentRoomUpdateInput


def get_treatment_rooms(db: Session, clinic_id: int, include_inactive: bool = False) -> List[TreatmentRoom]:
    query = db.query(TreatmentRoom).filter(TreatmentRoom.clinic_id == clinic_id)
    if not include_inactive:
        query = query.filter(TreatmentRoom.is_active == True)
    return query.order_by(TreatmentRoom.name.asc()).all()


def get_treatment_room_by_id(db: Session, clinic_id: int, room_id: int) -> TreatmentRoom:
    room = db.query(TreatmentRoom).filter(
        TreatmentRoom.id == room_id,
        TreatmentRoom.clinic_id == clinic_id
    ).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tedavi odası/koltuğu bulunamadı."
        )
    return room


def create_treatment_room(db: Session, clinic_id: int, data: TreatmentRoomCreateInput) -> TreatmentRoom:
    # Name uniqueness check within clinic
    existing = db.query(TreatmentRoom).filter(
        TreatmentRoom.clinic_id == clinic_id,
        TreatmentRoom.name == data.name.strip()
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{data.name.strip()}' isimli tedavi odası/koltuğu zaten mevcut."
        )

    room = TreatmentRoom(
        clinic_id=clinic_id,
        name=data.name.strip(),
        code=data.code.strip() if data.code else None,
        room_type=data.room_type.strip() if data.room_type else None,
        notes=data.notes.strip() if data.notes else None,
        is_active=True,
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


def update_treatment_room(db: Session, clinic_id: int, room_id: int, data: TreatmentRoomUpdateInput) -> TreatmentRoom:
    room = get_treatment_room_by_id(db, clinic_id, room_id)

    if data.name is not None:
        new_name = data.name.strip()
        existing = db.query(TreatmentRoom).filter(
            TreatmentRoom.clinic_id == clinic_id,
            TreatmentRoom.name == new_name,
            TreatmentRoom.id != room_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"'{new_name}' isimli başka bir tedavi odası zaten mevcut."
            )
        room.name = new_name

    if data.code is not None:
        room.code = data.code.strip() if data.code else None
    if data.room_type is not None:
        room.room_type = data.room_type.strip() if data.room_type else None
    if data.is_active is not None:
        room.is_active = data.is_active
    if data.notes is not None:
        room.notes = data.notes.strip() if data.notes else None

    db.commit()
    db.refresh(room)
    return room


def soft_deactivate_treatment_room(db: Session, clinic_id: int, room_id: int) -> TreatmentRoom:
    room = get_treatment_room_by_id(db, clinic_id, room_id)
    room.is_active = False
    db.commit()
    db.refresh(room)
    return room


def reactivate_treatment_room(db: Session, clinic_id: int, room_id: int) -> TreatmentRoom:
    room = get_treatment_room_by_id(db, clinic_id, room_id)
    room.is_active = True
    db.commit()
    db.refresh(room)
    return room
