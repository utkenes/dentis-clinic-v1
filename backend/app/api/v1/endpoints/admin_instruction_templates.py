from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.schemas.instruction import (
    InstructionTemplateCreateInput,
    InstructionTemplateUpdateInput,
    InstructionTemplateResponse,
)
from app.services import instruction_service

router = APIRouter()


@router.get("", response_model=List[InstructionTemplateResponse])
def sablonlari_listele(
    active_only: bool = Query(True),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    return instruction_service.list_instruction_templates(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        active_only=active_only,
    )


@router.post("", response_model=InstructionTemplateResponse, status_code=status.HTTP_201_CREATED)
def sablon_olustur(
    input_data: InstructionTemplateCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    return instruction_service.create_instruction_template(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        input_data=input_data,
        actor_user=mevcut_admin,
    )


@router.patch("/{template_id}", response_model=InstructionTemplateResponse)
def sablon_guncelle(
    template_id: int,
    input_data: InstructionTemplateUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    return instruction_service.update_instruction_template(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        template_id=template_id,
        input_data=input_data,
        actor_user=mevcut_admin,
    )


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def sablon_pasife_al(
    template_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
):
    instruction_service.delete_instruction_template(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        template_id=template_id,
    )
