from app.db.base import Base
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.patient_preference import PatientPreference
from app.models.doctor import Doctor, doctor_services
from app.models.service import Service
from app.models.schedule import DoctorSchedule, DoctorTimeOff
from app.models.appointment import Appointment, AppointmentStatus, CancellationReason
from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.audit_log import AuditLog
from app.models.clinical import (
    ClinicalRecord,
    ToothFinding,
    TreatmentPlan,
    TreatmentPlanItem,
    ClinicalProcedure,
    ClinicalNote,
    ClinicalNoteAmendment,
)
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.models.clinical_document import ClinicalDocument, DocumentType
from app.models.patient_attachment import PatientAttachment, AttachmentCategory
from app.models.consent import ConsentTemplate, PatientConsent, ConsentType, ConsentStatus

from app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
from app.models.instruction import PostTreatmentInstructionTemplate, PatientInstruction
from app.models.dental_lab import DentalLab, LabJob, LabJobType, LabJobStatus
from app.models.recall_task import Recall, RecallType, RecallStatus, ClinicalTask, TaskStatus, PriorityLevel
from app.models.treatment_room import TreatmentRoom
from app.models.inventory import (
    InventoryItem,
    InventoryLot,
    StockMovement,
    ProcedureMaterialUsage,
    InventoryCategory,
    InventoryUnit,
    StockMovementType,
)
from app.models.saas import (
    SubscriptionPlan,
    PlanFeature,
    PlanLimit,
    ClinicSubscription,
    BillingCustomer,
    BillingSubscription,
    BillingWebhookEvent,
    StaffInvitation,
    PlanCode,
    BillingCycle,
    WebhookStatus,
)

from app.models.security import PasswordResetToken
from app.models.communication import (
    CommunicationTemplate,
    CommunicationAutomationRule,
    CommunicationMessage,
    CommunicationAttempt,
    CommunicationChannel,
    CommunicationMessageStatus,
    AutomationEventType,
)
from app.models.ai_triage import AiTriageLog, AiRadiologyScan

__all__ = [
    "Base",
    "Clinic",
    "User",
    "UserRole",
    "Patient",
    "PatientPreference",
    "Doctor",
    "doctor_services",
    "Service",
    "DoctorSchedule",
    "DoctorTimeOff",
    "Appointment",
    "AppointmentStatus",
    "CancellationReason",
    "Notification",
    "NotificationChannel",
    "NotificationStatus",
    "AuditLog",
    "ClinicalRecord",
    "ToothFinding",
    "TreatmentPlan",
    "TreatmentPlanItem",
    "ClinicalProcedure",
    "ClinicalNote",
    "ClinicalNoteAmendment",
    "PatientIntake",
    "IntakeStatus",
    "ClinicalDocument",
    "DocumentType",
    "PatientAttachment",
    "AttachmentCategory",
    "ConsentTemplate",
    "PatientConsent",
    "ConsentType",
    "ConsentStatus",
    "Prescription",
    "PrescriptionItem",
    "PrescriptionStatus",
    "PostTreatmentInstructionTemplate",
    "PatientInstruction",
    "DentalLab",
    "LabJob",
    "LabJobType",
    "LabJobStatus",
    "Recall",
    "RecallType",
    "RecallStatus",
    "ClinicalTask",
    "TaskStatus",
    "PriorityLevel",
    "TreatmentRoom",
    "InventoryItem",
    "InventoryLot",
    "StockMovement",
    "ProcedureMaterialUsage",
    "InventoryCategory",
    "InventoryUnit",
    "StockMovementType",
    "SubscriptionPlan",
    "PlanFeature",
    "PlanLimit",
    "ClinicSubscription",
    "BillingCustomer",
    "BillingSubscription",
    "BillingWebhookEvent",
    "StaffInvitation",
    "PlanCode",
    "BillingCycle",
    "WebhookStatus",
    "PasswordResetToken",
    "CommunicationTemplate",
    "CommunicationAutomationRule",
    "CommunicationMessage",
    "CommunicationAttempt",
    "CommunicationChannel",
    "CommunicationMessageStatus",
    "AutomationEventType",
    "AiTriageLog",
    "AiRadiologyScan",
]


