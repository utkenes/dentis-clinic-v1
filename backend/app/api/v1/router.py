"""
API v1 Ana Yönlendirici (Router).
"""

from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    admin_doctors,
    admin_services,
    admin_appointments,
    admin_patients,
    admin_clinical,
    admin_clinic,
    admin_audit_logs,
    admin_dashboard,
    admin_notifications,
    public_clinics,
    availability,
    appointments,
    patient_notifications,
    doctor,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(doctor.router, prefix="/doctor", tags=["Doctor Portal"])
api_router.include_router(admin_doctors.router, prefix="/admin/doctors", tags=["Admin Doctors"])
api_router.include_router(admin_services.router, prefix="/admin/services", tags=["Admin Services"])
api_router.include_router(admin_appointments.router, prefix="/admin/appointments", tags=["Admin Appointments"])
api_router.include_router(admin_patients.router, prefix="/admin/patients", tags=["Admin Patients"])
api_router.include_router(admin_clinical.router, prefix="/admin/patients", tags=["Admin Clinical Records"])
api_router.include_router(admin_clinic.router, prefix="/admin/clinic", tags=["Admin Clinic"])
api_router.include_router(admin_audit_logs.router, prefix="/admin/audit-logs", tags=["Admin Audit Logs"])
api_router.include_router(admin_dashboard.router, prefix="/admin/dashboard", tags=["Admin Dashboard"])
api_router.include_router(admin_notifications.router, prefix="/admin/notifications", tags=["Admin Notifications"])
api_router.include_router(public_clinics.router, prefix="/clinics", tags=["Public Clinics"])
api_router.include_router(availability.router, prefix="/clinics", tags=["Availability"])
api_router.include_router(appointments.router, prefix="/appointments", tags=["Appointments"])
api_router.include_router(patient_notifications.router, prefix="", tags=["Patient Notifications & Preferences"])


