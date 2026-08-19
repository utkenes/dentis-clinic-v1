"""
API v1 Ana Yönlendirici (Router).
"""

from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    admin_doctors,
    admin_services,
    public_clinics,
    availability,
    appointments,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(admin_doctors.router, prefix="/admin/doctors", tags=["Admin Doctors"])
api_router.include_router(admin_services.router, prefix="/admin/services", tags=["Admin Services"])
api_router.include_router(public_clinics.router, prefix="/clinics", tags=["Public Clinics"])
api_router.include_router(availability.router, prefix="/clinics", tags=["Availability"])
api_router.include_router(appointments.router, prefix="/appointments", tags=["Appointments"])
