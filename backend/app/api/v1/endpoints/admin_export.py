from typing import Any
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.services import export_service

router = APIRouter()


@router.get("/patients")
def hastalar_csv_aktar(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik hastalarını CSV formatında indirir. Sadece ADMIN yetkisine açıktır.
    """
    csv_data = export_service.export_patients_csv(db, mevcut_admin.clinic_id)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=patients_export.csv"}
    )


@router.get("/appointments")
def randevular_csv_aktar(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik randevularını CSV formatında indirir. Sadece ADMIN yetkisine açıktır.
    """
    csv_data = export_service.export_appointments_csv(db, mevcut_admin.clinic_id)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=appointments_export.csv"}
    )


@router.get("/audit-logs")
def denetim_izleri_csv_aktar(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik audit loglarını CSV formatında indirir. Sadece ADMIN yetkisine açıktır.
    """
    csv_data = export_service.export_audit_logs_csv(db, mevcut_admin.clinic_id)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_logs_export.csv"}
    )
