"""
Randevu Uygunluk (Availability) Pydantic Şemaları.
"""

from datetime import datetime, date
from typing import List
from pydantic import BaseModel, ConfigDict


class SlotBilgisi(BaseModel):
    """
    Randevu için alınabilir tek bir zaman dilimini temsil eder.
    """
    start_datetime: datetime
    end_datetime: datetime

    model_config = ConfigDict(from_attributes=True)


class MusaittikYaniti(BaseModel):
    """
    Klinik ve doktor bazlı randevu uygunluk saatleri yanıtı.
    """
    date: date
    clinic_id: int
    doctor_id: int
    service_id: int
    duration_minutes: int
    slots: List[SlotBilgisi]

    model_config = ConfigDict(from_attributes=True)
