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
    admin_staff,
    public_clinics,
    availability,
    appointments,
    patient_notifications,
    doctor,
    doctor_appointments,
    doctor_patients,
    doctor_services,
    patient_intake,
    patient_documents,
    patient_consents,
    doctor_intake,
    doctor_documents,
    admin_consent_templates,
    documents,
    doctor_prescriptions,
    patient_prescriptions,
    admin_instruction_templates,
    doctor_instructions,
    patient_instructions,
    admin_labs,
    doctor_lab_jobs,
    admin_recalls,
    doctor_recalls,
    admin_tasks,
    doctor_tasks,
    admin_operations,
    admin_treatment_rooms,
    doctor_today,
    admin_inventory,
    admin_sterilization,
    doctor_inventory,
    admin_patient_merge,
    patient_attachments,
    admin_consents,
    admin_search,
    admin_export,
    admin_subscription,
    billing_webhooks,
    admin_onboarding,
    admin_invitations,
    platform_admin,
    admin_security,
    admin_analytics,
    doctor_analytics,
    admin_communications,
    admin_communication_templates,
    admin_communication_settings,
    patient_communications,
    ai_clinical,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(ai_clinical.router, prefix="/ai", tags=["AI Radiology & Clinical Assistant"])
api_router.include_router(admin_security.router, prefix="/admin/settings", tags=["Admin Security Settings"])
api_router.include_router(admin_analytics.router, prefix="/admin/analytics", tags=["Admin Clinic Analytics"])
api_router.include_router(doctor_analytics.router, prefix="/doctor", tags=["Doctor Personal Analytics"])
api_router.include_router(admin_communications.router, prefix="/admin/communications", tags=["Admin Communication Center"])
api_router.include_router(admin_communication_templates.router, prefix="/admin/communication-templates", tags=["Admin Communication Templates"])
api_router.include_router(admin_communication_settings.router, prefix="/admin/settings", tags=["Admin Communication Settings"])
api_router.include_router(patient_communications.router, prefix="/patient", tags=["Patient Communication History"])


api_router.include_router(admin_subscription.router, prefix="/admin/subscription", tags=["Admin Subscription & Plan Management"])
api_router.include_router(billing_webhooks.router, prefix="/billing/webhooks", tags=["Billing Webhooks"])
api_router.include_router(admin_onboarding.router, prefix="/admin/onboarding", tags=["Admin Clinic Onboarding Wizard"])
api_router.include_router(admin_invitations.router, prefix="/admin/staff/invitations", tags=["Admin Staff & Doctor Invitations"])
api_router.include_router(platform_admin.router, prefix="/platform", tags=["Platform Admin SaaS Operations"])
api_router.include_router(doctor_services.router, prefix="/doctor", tags=["Doctor Services"])

api_router.include_router(doctor_appointments.router, prefix="/doctor", tags=["Doctor Appointments"])
api_router.include_router(doctor_patients.router, prefix="/doctor", tags=["Doctor Patients Workspace"])
api_router.include_router(doctor_today.router, prefix="/doctor", tags=["Doctor Today Chairside"])
api_router.include_router(doctor_inventory.router, prefix="/doctor", tags=["Doctor Inventory & Sterilization"])
api_router.include_router(doctor.router, prefix="/doctor", tags=["Doctor Portal"])
api_router.include_router(doctor_intake.router, prefix="/doctor", tags=["Doctor Intake"])
api_router.include_router(doctor_documents.router, prefix="/doctor", tags=["Doctor Documents & Timeline"])
api_router.include_router(doctor_prescriptions.router, prefix="/doctor", tags=["Doctor Prescriptions"])
api_router.include_router(doctor_instructions.router, prefix="/doctor", tags=["Doctor Care Instructions"])
api_router.include_router(doctor_lab_jobs.router, prefix="/doctor", tags=["Doctor Dental Lab Jobs"])
api_router.include_router(doctor_recalls.router, prefix="/doctor", tags=["Doctor Recalls"])
api_router.include_router(doctor_tasks.router, prefix="/doctor", tags=["Doctor Clinical Tasks"])
api_router.include_router(patient_intake.router, prefix="/patient", tags=["Patient Intake"])
api_router.include_router(patient_documents.router, prefix="/patient/documents", tags=["Patient Documents"])
api_router.include_router(patient_consents.router, prefix="/patient/consents", tags=["Patient Consents"])
api_router.include_router(patient_attachments.router, prefix="/patients", tags=["Patient Attachments"])
api_router.include_router(admin_consents.router, prefix="/admin/consents", tags=["Admin Consents & Templates"])
api_router.include_router(admin_patient_merge.router, prefix="/admin/patients", tags=["Admin Patient Merge"])
api_router.include_router(admin_search.router, prefix="/admin/search", tags=["Global Admin Search"])
api_router.include_router(admin_export.router, prefix="/admin/export", tags=["Admin Data Exports"])
api_router.include_router(patient_prescriptions.router, prefix="/patient", tags=["Patient Prescriptions"])
api_router.include_router(patient_instructions.router, prefix="/patient", tags=["Patient Instructions"])
api_router.include_router(documents.router, prefix="/documents", tags=["Secure Documents"])
api_router.include_router(admin_inventory.router, prefix="/admin", tags=["Admin Inventory"])
api_router.include_router(admin_sterilization.router, prefix="/admin", tags=["Admin Sterilization & Sets"])
api_router.include_router(admin_operations.router, prefix="/admin", tags=["Admin Clinic Operations"])
api_router.include_router(admin_treatment_rooms.router, prefix="/admin", tags=["Admin Treatment Rooms"])
api_router.include_router(admin_consent_templates.router, prefix="/admin/consent-templates", tags=["Admin Consent Templates"])
api_router.include_router(admin_instruction_templates.router, prefix="/admin/instruction-templates", tags=["Admin Instruction Templates"])
api_router.include_router(admin_labs.router, prefix="/admin", tags=["Admin Dental Labs & Lab Jobs"])
api_router.include_router(admin_recalls.router, prefix="/admin", tags=["Admin Recalls"])
api_router.include_router(admin_tasks.router, prefix="/admin", tags=["Admin Clinical Tasks"])
api_router.include_router(admin_doctors.router, prefix="/admin/doctors", tags=["Admin Doctors"])
api_router.include_router(admin_staff.router, prefix="/admin/users", tags=["Admin Staff User Management"])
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

