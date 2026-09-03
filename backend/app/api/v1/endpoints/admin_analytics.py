from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir, mevcut_personel_getir
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsTimeWindow,
    ClinicAnalyticsSummary,
    DoctorAnalyticsResponse,
    RecallAnalyticsResponse,
    LabAnalyticsResponse,
    InventoryAnalyticsResponse,
    SterilizationAnalyticsResponse,
)
from app.services import analytics_service
from app.services.entitlement_service import check_feature_entitlement


router = APIRouter()


@router.get("/summary", response_model=ClinicAnalyticsSummary)
def klinik_analitik_ozetini_getir(
    time_window: AnalyticsTimeWindow = Query(AnalyticsTimeWindow.LAST_30_DAYS),
    start_date: Optional[str] = Query(None, description="ISO Format YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="ISO Format YYYY-MM-DD"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik bazlı genel analitik metrikleri getirir.
    Entitlement check: 'analytics' feature entitlement zorunludur.
    """
    check_feature_entitlement(db=db, clinic_id=mevcut_admin.clinic_id, feature_key="analytics")



    return analytics_service.get_clinic_analytics_summary(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        time_window=time_window,
        custom_start=start_date,
        custom_end=end_date,
    )


@router.get("/doctors", response_model=DoctorAnalyticsResponse)
def doktor_is_yuku_analizini_getir(
    time_window: AnalyticsTimeWindow = Query(AnalyticsTimeWindow.LAST_30_DAYS),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinikteki tüm doktorların randevu, hasta ve performans metriklerini getirir.
    """
    check_feature_entitlement(db=db, clinic_id=mevcut_admin.clinic_id, feature_key="analytics")

    return analytics_service.get_doctor_analytics(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        time_window=time_window,
    )


@router.get("/export")
def analitik_raporunu_csv_dışa_aktar(
    time_window: AnalyticsTimeWindow = Query(AnalyticsTimeWindow.LAST_30_DAYS),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Analitik verilerini CSV formatında dışa aktarır.
    Audit log üretilir (ANALYTICS_REPORT_EXPORTED).
    """
    check_feature_entitlement(db=db, clinic_id=mevcut_admin.clinic_id, feature_key="analytics")


    summary = analytics_service.get_clinic_analytics_summary(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        time_window=time_window,
    )

    csv_content = analytics_service.generate_analytics_csv(summary)

    from app.services import audit_service
    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="ANALYTICS_REPORT_EXPORTED",
        entity_type="analytics_report",
        entity_id=mevcut_admin.clinic_id,
        new_values={"time_window": time_window.value},
    )

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=dentis_analytics_{mevcut_admin.clinic_id}.csv"},
    )
