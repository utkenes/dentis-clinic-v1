"""phase13_patient_intake_documents_and_consent

Revision ID: 008_phase13_patient_intake_documents_and_consent
Revises: 007_phase12_doctor_portal_and_time_off
Create Date: 2026-08-28 15:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '008_phase13_patient_intake_documents_and_consent'
down_revision: Union[str, None] = '007_phase12_doctor_portal_and_time_off'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enums
    intake_status_enum = sa.Enum('NOT_STARTED', 'IN_PROGRESS', 'COMPLETED', 'REVIEWED', name='intakestatus')
    intake_status_enum.create(op.get_bind(), checkfirst=True)

    document_type_enum = sa.Enum(
        'PANORAMIC_XRAY', 'PERIAPICAL_XRAY', 'BITEWING_XRAY', 'CBCT',
        'INTRAORAL_PHOTO', 'EXTRAORAL_PHOTO', 'LAB_REPORT', 'MEDICAL_REPORT',
        'REFERRAL', 'PRESCRIPTION_DOCUMENT', 'CONSENT_DOCUMENT', 'OTHER',
        name='documenttype'
    )
    document_type_enum.create(op.get_bind(), checkfirst=True)

    consent_type_enum = sa.Enum(
        'GENERAL_TREATMENT_CONSENT', 'EXTRACTION_CONSENT', 'IMPLANT_CONSENT',
        'SURGERY_CONSENT', 'ROOT_CANAL_CONSENT', 'ORTHODONTIC_CONSENT',
        'DATA_PRIVACY_CONSENT', 'PHOTO_CONSENT', 'CUSTOM',
        name='consenttype'
    )
    consent_type_enum.create(op.get_bind(), checkfirst=True)

    consent_status_enum = sa.Enum('PENDING', 'ACCEPTED', 'DECLINED', 'REVOKED', name='consentstatus')
    consent_status_enum.create(op.get_bind(), checkfirst=True)

    # 2. Table: patient_intakes
    op.create_table(
        'patient_intakes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=False),
        sa.Column('status', intake_status_enum, server_default='NOT_STARTED', nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('previous_version_id', sa.Integer(), nullable=True),
        sa.Column('personal_info', sa.Text(), nullable=True),
        sa.Column('medical_history', sa.Text(), nullable=True),
        sa.Column('medications', sa.Text(), nullable=True),
        sa.Column('allergies', sa.Text(), nullable=True),
        sa.Column('special_conditions', sa.Text(), nullable=True),
        sa.Column('dental_complaint', sa.Text(), nullable=True),
        sa.Column('lifestyle', sa.Text(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reviewed_by_doctor_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['previous_version_id'], ['patient_intakes.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['reviewed_by_doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_patient_intakes_id'), 'patient_intakes', ['id'], unique=False)
    op.create_index(op.f('ix_patient_intakes_clinic_id'), 'patient_intakes', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_patient_intakes_patient_id'), 'patient_intakes', ['patient_id'], unique=False)
    op.create_index(op.f('ix_patient_intakes_appointment_id'), 'patient_intakes', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_patient_intakes_status'), 'patient_intakes', ['status'], unique=False)

    # 3. Table: clinical_documents (patient_visible defaults to False, includes checksum_sha256)
    op.create_table(
        'clinical_documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('doctor_id', sa.Integer(), nullable=True),
        sa.Column('uploaded_by_user_id', sa.Integer(), nullable=False),
        sa.Column('document_type', document_type_enum, nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('checksum_sha256', sa.String(length=64), nullable=False),
        sa.Column('document_date', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('patient_visible', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('tooth_number', sa.String(length=20), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['uploaded_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('storage_key')
    )
    op.create_index(op.f('ix_clinical_documents_id'), 'clinical_documents', ['id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_clinic_id'), 'clinical_documents', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_patient_id'), 'clinical_documents', ['patient_id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_appointment_id'), 'clinical_documents', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_doctor_id'), 'clinical_documents', ['doctor_id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_uploaded_by_user_id'), 'clinical_documents', ['uploaded_by_user_id'], unique=False)
    op.create_index(op.f('ix_clinical_documents_document_type'), 'clinical_documents', ['document_type'], unique=False)
    op.create_index(op.f('ix_clinical_documents_patient_visible'), 'clinical_documents', ['patient_visible'], unique=False)
    op.create_index(op.f('ix_clinical_documents_is_deleted'), 'clinical_documents', ['is_deleted'], unique=False)

    # 4. Table: consent_templates
    op.create_table(
        'consent_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('consent_type', consent_type_enum, nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_consent_templates_id'), 'consent_templates', ['id'], unique=False)
    op.create_index(op.f('ix_consent_templates_clinic_id'), 'consent_templates', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_consent_templates_consent_type'), 'consent_templates', ['consent_type'], unique=False)
    op.create_index(op.f('ix_consent_templates_is_active'), 'consent_templates', ['is_active'], unique=False)

    # 5. Table: patient_consents (stores accepted_by_user_id and decision_metadata)
    op.create_table(
        'patient_consents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('template_id', sa.Integer(), nullable=False),
        sa.Column('template_version', sa.Integer(), nullable=False),
        sa.Column('content_snapshot', sa.Text(), nullable=False),
        sa.Column('status', consent_status_enum, server_default='PENDING', nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('declined_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('accepted_by_user_id', sa.Integer(), nullable=True),
        sa.Column('patient_name_snapshot', sa.String(length=255), nullable=True),
        sa.Column('decision_metadata', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['accepted_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['template_id'], ['consent_templates.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_patient_consents_id'), 'patient_consents', ['id'], unique=False)
    op.create_index(op.f('ix_patient_consents_clinic_id'), 'patient_consents', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_patient_consents_patient_id'), 'patient_consents', ['patient_id'], unique=False)
    op.create_index(op.f('ix_patient_consents_appointment_id'), 'patient_consents', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_patient_consents_template_id'), 'patient_consents', ['template_id'], unique=False)
    op.create_index(op.f('ix_patient_consents_status'), 'patient_consents', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('patient_consents')
    op.drop_table('consent_templates')
    op.drop_table('clinical_documents')
    op.drop_table('patient_intakes')

    bind = op.get_bind()
    sa.Enum(name='consentstatus').drop(bind, checkfirst=True)
    sa.Enum(name='consenttype').drop(bind, checkfirst=True)
    sa.Enum(name='documenttype').drop(bind, checkfirst=True)
    sa.Enum(name='intakestatus').drop(bind, checkfirst=True)
