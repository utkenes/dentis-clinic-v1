"""
Dashboard Özet İstatistik Pydantic Şemaları.
"""

from typing import List
from pydantic import BaseModel, ConfigDict
from app.schemas.appointment import RandevuCevabi


class DashboardSummaryResponse(BaseModel):
    today_appointments_count: int
    upcoming_appointments_count: int
    active_doctors_count: int
    active_services_count: int
    today_feed: List[RandevuCevabi] = []

    model_config = ConfigDict(from_attributes=True)
