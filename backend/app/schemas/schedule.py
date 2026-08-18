"""
Doktor Çalışma Saatleri Planı ve İzin Dönemi Pydantic Şemaları.
"""

from datetime import time, datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# Çalışma Saatleri (Schedule) Şemaları
class CalismaPlaniOlusturIstegi(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0 = Pazartesi, 6 = Pazar")
    start_time: time
    end_time: time


class CalismaPlaniCevabi(BaseModel):
    id: int
    clinic_id: int
    doctor_id: int
    day_of_week: int
    start_time: time
    end_time: time
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# Doktor İzin Dönemi (Time Off) Şemaları
class IzinDonemiOlusturIstegi(BaseModel):
    start_datetime: datetime
    end_datetime: datetime
    reason: Optional[str] = None


class IzinDonemiGuncelleIstegi(BaseModel):
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    reason: Optional[str] = None


class IzinDonemiCevabi(BaseModel):
    id: int
    clinic_id: int
    doctor_id: int
    start_datetime: datetime
    end_datetime: datetime
    reason: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
