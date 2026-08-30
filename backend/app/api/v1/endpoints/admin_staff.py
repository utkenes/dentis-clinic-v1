"""
Yönetici (Admin) Personel (STAFF) Kullanıcısı Yönetimi Uç Noktaları.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User, UserRole
from app.schemas.user import UserResponse, StaffOlusturIstegi
from app.schemas.doctor_patient_workspace import (
    StaffListItemResponse,
    StaffUpdateInput,
    StaffStatusUpdateInput,
    StaffPasswordResetInput,
)
from app.core.security import sifre_hashle
from app.services import audit_service

router = APIRouter()


@router.get("/staff", response_model=List[StaffListItemResponse])
def personelleri_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinikteki tüm STAFF (Personel) hesaplarını listeler.
    Sadece ADMIN rolü erişebilir.
    """
    return (
        db.query(User)
        .filter(User.clinic_id == mevcut_admin.clinic_id, User.role == UserRole.STAFF)
        .order_by(User.created_at.desc())
        .all()
    )


@router.post("/staff", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def yeni_personel_olustur(
    veri: StaffOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Sadece ADMIN rolüne sahip kullanıcılar yeni STAFF (Personel) hesabı tanımlayabilir.
    Halka açık kayıttan personel hesabı açılamaz.
    """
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


@router.get("/staff/{staff_id}", response_model=StaffListItemResponse)
def personel_detay_getir(
    staff_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """Personel detayını getirir."""
    personel = (
        db.query(User)
        .filter(User.id == staff_id, User.clinic_id == mevcut_admin.clinic_id, User.role == UserRole.STAFF)
        .first()
    )
    if not personel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Personel kaydı bulunamadı.",
        )
    return personel


@router.patch("/staff/{staff_id}", response_model=StaffListItemResponse)
def personel_guncelle(
    staff_id: int,
    veri: StaffUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """Personel bilgilerini (e-posta, aktiflik) günceller."""
    personel = (
        db.query(User)
        .filter(User.id == staff_id, User.clinic_id == mevcut_admin.clinic_id, User.role == UserRole.STAFF)
        .first()
    )
    if not personel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Personel kaydı bulunamadı.",
        )

    eski_values = {"email": personel.email, "is_active": personel.is_active}

    if veri.email and veri.email != personel.email:
        cakisma = db.query(User).filter(User.email == veri.email, User.id != staff_id).first()
        if cakisma:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bu e-posta adresi başka bir kullanıcı tarafından kullanılmaktadır.",
            )
        personel.email = veri.email

    if veri.is_active is not None:
        personel.is_active = veri.is_active

    db.commit()
    db.refresh(personel)

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="STAFF_USER_UPDATE",
        entity_type="user",
        entity_id=personel.id,
        old_values=eski_values,
        new_values={"email": personel.email, "is_active": personel.is_active},
    )

    return personel


@router.patch("/staff/{staff_id}/status", response_model=StaffListItemResponse)
def personel_durum_degistir(
    staff_id: int,
    veri: StaffStatusUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """Personeli aktifleştirir veya deaktifleştirir (Deactivate/Reactivate)."""
    personel = (
        db.query(User)
        .filter(User.id == staff_id, User.clinic_id == mevcut_admin.clinic_id, User.role == UserRole.STAFF)
        .first()
    )
    if not personel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Personel kaydı bulunamadı.",
        )

    eski_durum = personel.is_active
    personel.is_active = veri.is_active

    db.commit()
    db.refresh(personel)

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="STAFF_USER_STATUS_CHANGE",
        entity_type="user",
        entity_id=personel.id,
        old_values={"is_active": eski_durum},
        new_values={"is_active": personel.is_active},
    )

    return personel


@router.post("/staff/{staff_id}/reset-password", response_model=StaffListItemResponse)
def personel_sifre_sifirla(
    staff_id: int,
    veri: StaffPasswordResetInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Admin personel için yeni şifre belirler.
    Güvenlik Uyarısı: Açık şifre kesinlikle yanıt olarak dönülmez; şifre hashlenerek saklanır ve audit edilir.
    """
    personel = (
        db.query(User)
        .filter(User.id == staff_id, User.clinic_id == mevcut_admin.clinic_id, User.role == UserRole.STAFF)
        .first()
    )
    if not personel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Personel kaydı bulunamadı.",
        )

    personel.password_hash = sifre_hashle(veri.new_password)
    db.commit()
    db.refresh(personel)

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="STAFF_PASSWORD_RESET",
        entity_type="user",
        entity_id=personel.id,
        new_values={"reset_by_admin": mevcut_admin.email},
    )

    return personel
