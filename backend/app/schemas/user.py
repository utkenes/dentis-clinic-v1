"""
Kullanıcı Pydantic Şemaları.

Güvenlik Gereksinimi: password_hash alanı kesinlikle dış dünyaya yanıt olarak dönülmez.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import UserRole


class UserBase(BaseModel):
    email: EmailStr
    clinic_id: Optional[int] = None


class UserCreate(UserBase):
    password: str
    role: UserRole = UserRole.PATIENT


class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StaffOlusturIstegi(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: str
