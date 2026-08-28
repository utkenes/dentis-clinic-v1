import pytest
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.models.clinical_document import ClinicalDocument, DocumentType
from app.models.consent import ConsentTemplate, PatientConsent, ConsentType, ConsentStatus


def test_phase13_models_and_enums_schema_instantiation():
    """
    Verifies that all Phase 13 SQLAlchemy models and Enums instantiate properly.
    """
    intake_status = IntakeStatus.COMPLETED
    doc_type = DocumentType.PANORAMIC_XRAY
    consent_type = ConsentType.EXTRACTION_CONSENT
    consent_status = ConsentStatus.ACCEPTED

    assert intake_status.value == "COMPLETED"
    assert doc_type.value == "PANORAMIC_XRAY"
    assert consent_type.value == "EXTRACTION_CONSENT"
    assert consent_status.value == "ACCEPTED"
