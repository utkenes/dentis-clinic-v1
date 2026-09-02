"""
Staff & Doctor Invitation Endpoints.
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.schemas.saas import (
    StaffInviteRequest,
    StaffInviteResponse,
    AcceptInviteRequest,
)
from app.services import invitation_service

router = APIRouter()


@router.post("", response_model=StaffInviteResponse)
def personel_davet_et(
    payload: StaffInviteRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik için yeni doktor veya personel davetiyesi oluşturur (Plan kotası kontrol edilir).
    """
    res = invitation_service.create_invitation(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        email=payload.email,
        role=payload.role,
        invited_by_user_id=mevcut_admin.id,
    )
    inv = res["invitation"]
    return {
        "id": inv.id,
        "clinic_id": inv.clinic_id,
        "email": inv.email,
        "role": inv.role,
        "expires_at": inv.expires_at.isoformat(),
        "invite_url": res["invite_url"],
        "created_at": inv.created_at.isoformat(),
    }


@router.get("", response_model=List[StaffInviteResponse])
def bekleyen_davetiyeleri_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Kliniğe ait bekleyen aktif davetiyeleri listeler.
    """
    invs = invitation_service.list_pending_invitations(db=db, clinic_id=mevcut_admin.clinic_id)
    return [
        {
            "id": inv.id,
            "clinic_id": inv.clinic_id,
            "email": inv.email,
            "role": inv.role,
            "expires_at": inv.expires_at.isoformat(),
            "invite_url": f"/accept-invite?token={inv.token_hash[:8]}...",
            "created_at": inv.created_at.isoformat(),
        }
        for inv in invs
    ]


@router.delete("/{invitation_id}")
def davetiyeyi_iptal_et(
    invitation_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Bekleyen bir davetiyeyi iptal eder (revoke).
    """
    inv = invitation_service.revoke_invitation(db=db, clinic_id=mevcut_admin.clinic_id, invitation_id=invitation_id)
    return {"message": "Davetiye başarıyla iptal edildi.", "id": inv.id}


@router.post("/accept")
def davetiyeyi_kabul_et(
    payload: AcceptInviteRequest,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Halka açık uç nokta: Davetiye token'ı ile hesabı aktifleştirir ve şifre belirler.
    """
    new_user = invitation_service.accept_invitation(
        db=db,
        token=payload.token,
        first_name=payload.first_name,
        last_name=payload.last_name,
        password=payload.password,
    )
    return {
        "message": "Hesabınız başarıyla oluşturuldu ve aktifleştirildi.",
        "user_id": new_user.id,
        "email": new_user.email,
        "role": new_user.role,
    }
