from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.schemas.analytics import DoctorWorkloadMetric, AnalyticsTimeWindow
from app.services import analytics_service

router = APIRouter()


@router.get("/analytics", response_model=DoctorWorkloadMetric)
def doktor_kendi_analitigini_getir(
    time_window: AnalyticsTimeWindow = AnalyticsTimeWindow.LAST_30_DAYS,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktorun yalnızca kendi performans ve iş yükü metriklerini getirir.
    Başka doktorların metrikleri otomatik olarak kısıtlanır.
    """
    if mevcut_kullanici.role != UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu uç noktaya yalnızca DOCTOR rolündeki kullanıcılar erişebilir.",
        )

    doctor = db.query(Doctor).filter(Doctor.user_id == mevcut_kullanici.id, Doctor.clinic_id == mevcut_kullanici.clinic_id).first()
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanıcıya bağlı doktor profili bulunamadı.",
        )

    res = analytics_service.get_doctor_analytics(
        db=db,
        clinic_id=mevcut_kullanici.clinic_id,
        doctor_id=doctor.id,
        time_window=time_window,
    )

    if not res.doctors:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doktor analitik verisi bulunamadı.")

    return res.doctors[0]
