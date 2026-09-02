"""
Staff Invitation Service: Clinic-bound, role-bound staff/doctor invitation management with token hashing.
"""

import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.saas import StaffInvitation
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.clinic import Clinic
from app.core.security import sifre_hashle
from app.services.entitlement_service import check_usage_limit


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def create_invitation(
    db: Session,
    clinic_id: int,
    email: str,
    role: str,
    invited_by_user_id: int,
) -> Dict[str, Any]:
    """
    Creates a new staff/doctor invitation after enforcing plan seat quotas.
    Returns invitation record + plaintext_token (shown once for sending email).
    """
    # 1. Enforce Quotas based on role
    if role == UserRole.DOCTOR.value:
        check_usage_limit(db, clinic_id, "max_doctors", increment=1)
    else:
        check_usage_limit(db, clinic_id, "max_staff", increment=1)

    # 2. Check if user already exists in this clinic
    existing_user = db.query(User).filter(User.email == email, User.clinic_id == clinic_id).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresine sahip bir kullanıcı bu klinikte zaten mevcuttur.",
        )

    # 3. Generate token and hash
    plaintext_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(plaintext_token)
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    invitation = StaffInvitation(
        clinic_id=clinic_id,
        email=email,
        role=role,
        token_hash=token_hash,
        invited_by_user_id=invited_by_user_id,
        expires_at=expires_at,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)

    return {
        "invitation": invitation,
        "plaintext_token": plaintext_token,
        "invite_url": f"/accept-invite?token={plaintext_token}",
    }


def list_pending_invitations(db: Session, clinic_id: int) -> List[StaffInvitation]:
    """
    Lists all non-accepted and non-revoked invitations for a clinic.
    """
    return (
        db.query(StaffInvitation)
        .filter(
            StaffInvitation.clinic_id == clinic_id,
            StaffInvitation.accepted_at.is_(None),
            StaffInvitation.revoked_at.is_(None),
        )
        .order_by(StaffInvitation.created_at.desc())
        .all()
    )


def revoke_invitation(db: Session, clinic_id: int, invitation_id: int) -> StaffInvitation:
    """
    Revokes an active pending invitation.
    """
    inv = (
        db.query(StaffInvitation)
        .filter(StaffInvitation.id == invitation_id, StaffInvitation.clinic_id == clinic_id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Davetiye bulunamadı.")

    inv.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(inv)
    return inv


def accept_invitation(
    db: Session,
    token: str,
    first_name: str,
    last_name: str,
    password: str,
) -> User:
    """
    Redeems a valid invitation token and creates the user account atomically.
    """
    token_hash = _hash_token(token)
    inv = db.query(StaffInvitation).filter(StaffInvitation.token_hash == token_hash).first()

    if not inv:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVITATION_INVALID",
                "message": "Geçersiz veya süresi dolmuş davetiye bağlantısı.",
                "detail": "Geçersiz veya süresi dolmuş davetiye bağlantısı.",
            },
        )

    if inv.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVITATION_INVALID",
                "message": "Bu davetiye iptal edilmiştir.",
                "detail": "Bu davetiye iptal edilmiştir.",
            },
        )

    if inv.accepted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVITATION_INVALID",
                "message": "Bu davetiye daha önce kabul edilmiştir.",
                "detail": "Bu davetiye daha önce kabul edilmiştir.",
            },
        )

    if inv.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVITATION_EXPIRED",
                "message": "Davetiyenin geçerlilik süresi dolmuştur.",
                "detail": "Davetiyenin geçerlilik süresi dolmuştur.",
            },
        )

    # Create User
    new_user = User(
        clinic_id=inv.clinic_id,
        email=inv.email,
        password_hash=sifre_hashle(password),
        role=inv.role,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    # If Doctor role, create Doctor entity
    if inv.role == UserRole.DOCTOR.value:
        doctor = Doctor(
            clinic_id=inv.clinic_id,
            user_id=new_user.id,
            first_name=first_name,
            last_name=last_name,
            specialty="Genel Diş Hekimliği",
            is_active=True,
        )
        db.add(doctor)

    inv.accepted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(new_user)
    return new_user
