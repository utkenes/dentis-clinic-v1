"""phase16_production_readiness

Revision ID: 012_phase16_production_readiness
Revises: 011_phase16_inventory_and_sterilization
Create Date: 2026-09-01 13:20:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '012_phase16_production_readiness'
down_revision: Union[str, None] = '011_phase16_inventory_and_sterilization'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        # Create ENUM type safely with raw SQL checkfirst
        bind.execute(sa.text("""
            DO $$ BEGIN
                CREATE TYPE attachmentcategory AS ENUM ('XRAY', 'PHOTO', 'REPORT', 'CONSENT_FORM', 'LAB_DOCUMENT', 'OTHER');
            EXCEPTION
                WHEN duplicate_object THEN null;
            END $$;
        """))

    # 1. Appointments Table Modifications
    op.add_column('appointments', sa.Column('cancelled_by_role', sa.String(length=50), nullable=True))
    op.add_column('appointments', sa.Column('rescheduled_from_appointment_id', sa.Integer(), sa.ForeignKey('appointments.id', ondelete='SET NULL'), nullable=True))
    op.add_column('appointments', sa.Column('reschedule_reason', sa.String(length=500), nullable=True))
    op.add_column('appointments', sa.Column('rescheduled_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('appointments', sa.Column('rescheduled_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True))
    op.add_column('appointments', sa.Column('is_admin_override', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('appointments', sa.Column('override_reason', sa.String(length=500), nullable=True))

    # 2. Clinical Notes Table Modifications
    op.add_column('clinical_notes', sa.Column('is_finalized', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('clinical_notes', sa.Column('finalized_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinical_notes', sa.Column('finalized_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True))
    op.create_index('ix_clinical_notes_is_finalized', 'clinical_notes', ['is_finalized'])

    # 3. Clinical Note Amendments Table
    op.create_table(
        'clinical_note_amendments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), sa.ForeignKey('clinics.id', ondelete='CASCADE'), nullable=False),
        sa.Column('clinical_note_id', sa.Integer(), sa.ForeignKey('clinical_notes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('reason', sa.String(length=500), nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_clinical_note_amendments_id', 'clinical_note_amendments', ['id'])
    op.create_index('ix_clinical_note_amendments_clinic_id', 'clinical_note_amendments', ['clinic_id'])
    op.create_index('ix_clinical_note_amendments_clinical_note_id', 'clinical_note_amendments', ['clinical_note_id'])

    # 4. Patients Table Modifications
    op.add_column('patients', sa.Column('date_of_birth', sa.String(length=20), nullable=True))
    op.add_column('patients', sa.Column('identity_number', sa.String(length=50), nullable=True))
    op.add_column('patients', sa.Column('is_archived', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('patients', sa.Column('merged_into_patient_id', sa.Integer(), sa.ForeignKey('patients.id', ondelete='SET NULL'), nullable=True))
    op.add_column('patients', sa.Column('merged_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('patients', sa.Column('merged_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True))
    op.create_index('ix_patients_identity_number', 'patients', ['identity_number'])
    op.create_index('ix_patients_is_archived', 'patients', ['is_archived'])

    # 5. Patient Attachments Table
    category_col = postgresql.ENUM('XRAY', 'PHOTO', 'REPORT', 'CONSENT_FORM', 'LAB_DOCUMENT', 'OTHER', name='attachmentcategory', create_type=False) if is_postgres else sa.String(length=50)
    op.create_table(
        'patient_attachments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), sa.ForeignKey('clinics.id', ondelete='CASCADE'), nullable=False),
        sa.Column('patient_id', sa.Integer(), sa.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('uploaded_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('category', category_col, nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index('ix_patient_attachments_id', 'patient_attachments', ['id'])
    op.create_index('ix_patient_attachments_clinic_id', 'patient_attachments', ['clinic_id'])
    op.create_index('ix_patient_attachments_patient_id', 'patient_attachments', ['patient_id'])


def downgrade() -> None:
    op.drop_table('patient_attachments')
    op.drop_table('clinical_note_amendments')

    op.drop_column('patients', 'merged_by_user_id')
    op.drop_column('patients', 'merged_at')
    op.drop_column('patients', 'merged_into_patient_id')
    op.drop_column('patients', 'is_archived')
    op.drop_column('patients', 'identity_number')
    op.drop_column('patients', 'date_of_birth')

    op.drop_column('clinical_notes', 'finalized_by_user_id')
    op.drop_column('clinical_notes', 'finalized_at')
    op.drop_column('clinical_notes', 'is_finalized')

    op.drop_column('appointments', 'override_reason')
    op.drop_column('appointments', 'is_admin_override')
    op.drop_column('appointments', 'rescheduled_by_user_id')
    op.drop_column('appointments', 'rescheduled_at')
    op.drop_column('appointments', 'reschedule_reason')
    op.drop_column('appointments', 'rescheduled_from_appointment_id')
    op.drop_column('appointments', 'cancelled_by_role')

