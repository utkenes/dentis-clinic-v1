"""
Doktor Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, ConfigDict
from app.schemas.service import HizmetCevabi
class DoktorBase(BaseModel):
    first_name: str
    last_name: str
    specialty: str
    bio: Optional[str] = None
    image_url: Optional[str] = None


class DoktorOlusturIstegi(DoktorBase):
    service_ids: Optional[List[int]] = None
    create_default_schedule: Optional[bool] = False
    create_login_account: Optional[bool] = False
    email: Optional[EmailStr] = None
    password: Optional[str] = None



class DoktorGuncelleIstegi(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    specialty: Optional[str] = None
    bio: Optional[str] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None
    service_ids: Optional[List[int]] = None



class DoktorCevabi(DoktorBase):
    id: int
    clinic_id: int
    is_active: bool
    created_at: datetime
    services: List[HizmetCevabi] = []

    model_config = ConfigDict(from_attributes=True)


class DoktorProfilGuncelleIstegi(BaseModel):
    phone: Optional[str] = None
    bio: Optional[str] = None
    image_url: Optional[str] = None


class DoctorSchedulePeriodResponse(BaseModel):
    id: int
    day_of_week: int
    start_time: str
    end_time: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class DoctorTimeOffResponse(BaseModel):
    id: int
    start_datetime: datetime
    end_datetime: datetime
    reason: Optional[str] = None
    status: str

    model_config = ConfigDict(from_attributes=True)


class DoctorScheduleResponse(BaseModel):
    working_periods: List[DoctorSchedulePeriodResponse] = []
    appointments: List[Any] = []
    approved_time_off: List[DoctorTimeOffResponse] = []

