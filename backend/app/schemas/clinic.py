"""
Klinik Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ClinicBase(BaseModel):
    name: str
    slug: str
    logo_url: Optional[str] = None
    primary_color: str = "#0EA5E9"
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    is_active: bool = True


class ClinicResponse(ClinicBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClinicUpdate(BaseModel):
    name: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
