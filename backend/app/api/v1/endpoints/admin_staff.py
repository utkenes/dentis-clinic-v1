"""
Yönetici (Admin) Personel (STAFF) Kullanıcısı Tanımlama Uç Noktası.
"""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User, UserRole
from app.schemas.user import UserResponse, StaffOlusturIstegi
from app.core.security import sifre_hashle
from app.services import audit_service

router = APIRouter()


@router.post("/staff", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def yeni_personel_olustur(
    veri: StaffOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Sadece ADMIN rolüne sahip yetkili kullanıcılar yeni STAFF (Personel) hesabı tanımlayabilir.
    Halka açık kayıttan personel hesabı açılamaz.
    """
    # Aynı e-posta adresiyle kullanıcı var mı kontrol et
    mevcut_kullanici = db.query(User).filter(User.email == veri.email).first()
    if mevcut_kullanici:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile zaten kayıtlı bir kullanıcı hesabı bulunmaktadır.",
        )

    yeni_personel = User(
        clinic_id=mevcut_admin.clinic_id,
        email=veri.email,
        password_hash=sifre_hashle(veri.password),
        role=UserRole.STAFF,
        is_active=True,
    )
    db.add(yeni_personel)
    db.commit()
    db.refresh(yeni_personel)

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="STAFF_USER_CREATE",
        entity_type="user",
        entity_id=yeni_personel.id,
        new_values={"created_email": veri.email, "role": "STAFF"},
    )

    return yeni_personel
