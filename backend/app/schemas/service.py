"""
Hizmet (Servis) Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class HizmetBase(BaseModel):
    name: str
    description: Optional[str] = None
    duration_minutes: int = Field(..., gt=0, description="Hizmet süresi pozitif dakika olarak girilmelidir")


class HizmetOlusturIstegi(HizmetBase):
    pass


class HizmetGuncelleIstegi(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    duration_minutes: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None


class HizmetCevabi(HizmetBase):
    id: int
    clinic_id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
