"""phase11_clinical_domain

Revision ID: 005_phase11_clinical_domain
Revises: 004_phase9_patient_communications
Create Date: 2026-08-26 12:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '005_phase11_clinical_domain'
down_revision: Union[str, None] = '004_phase9_patient_communications'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. clinical_records
    op.create_table(
        'clinical_records',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('clinic_id', 'patient_id', name='uq_clinical_records_clinic_patient')
    )
    op.create_index(op.f('ix_clinical_records_id'), 'clinical_records', ['id'], unique=False)
    op.create_index(op.f('ix_clinical_records_clinic_id'), 'clinical_records', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_clinical_records_patient_id'), 'clinical_records', ['patient_id'], unique=False)

    # 2. tooth_findings
    op.create_table(
        'tooth_findings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('clinical_record_id', sa.Integer(), nullable=False),
        sa.Column('tooth_number', sa.Integer(), nullable=False),
        sa.Column('finding_type', sa.String(length=50), nullable=False),
        sa.Column('surface', sa.String(length=20), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=30), server_default='ACTIVE', nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinical_record_id'], ['clinical_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tooth_findings_id'), 'tooth_findings', ['id'], unique=False)
    op.create_index(op.f('ix_tooth_findings_clinic_id'), 'tooth_findings', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_tooth_findings_patient_id'), 'tooth_findings', ['patient_id'], unique=False)
    op.create_index(op.f('ix_tooth_findings_clinical_record_id'), 'tooth_findings', ['clinical_record_id'], unique=False)
    op.create_index(op.f('ix_tooth_findings_tooth_number'), 'tooth_findings', ['tooth_number'], unique=False)
    op.create_index(op.f('ix_tooth_findings_finding_type'), 'tooth_findings', ['finding_type'], unique=False)

    # 3. treatment_plans
    op.create_table(
        'treatment_plans',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('clinical_record_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=30), server_default='DRAFT', nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinical_record_id'], ['clinical_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_treatment_plans_id'), 'treatment_plans', ['id'], unique=False)
    op.create_index(op.f('ix_treatment_plans_clinic_id'), 'treatment_plans', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_treatment_plans_patient_id'), 'treatment_plans', ['patient_id'], unique=False)
    op.create_index(op.f('ix_treatment_plans_clinical_record_id'), 'treatment_plans', ['clinical_record_id'], unique=False)
    op.create_index(op.f('ix_treatment_plans_status'), 'treatment_plans', ['status'], unique=False)

    # 4. treatment_plan_items
    op.create_table(
        'treatment_plan_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('treatment_plan_id', sa.Integer(), nullable=False),
        sa.Column('tooth_number', sa.Integer(), nullable=True),
        sa.Column('service_id', sa.Integer(), nullable=True),
        sa.Column('procedure_name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=30), server_default='PLANNED', nullable=False),
        sa.Column('estimated_cost', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('sequence_order', sa.Integer(), server_default='1', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['treatment_plan_id'], ['treatment_plans.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['service_id'], ['services.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_treatment_plan_items_id'), 'treatment_plan_items', ['id'], unique=False)
    op.create_index(op.f('ix_treatment_plan_items_clinic_id'), 'treatment_plan_items', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_treatment_plan_items_treatment_plan_id'), 'treatment_plan_items', ['treatment_plan_id'], unique=False)
    op.create_index(op.f('ix_treatment_plan_items_tooth_number'), 'treatment_plan_items', ['tooth_number'], unique=False)
    op.create_index(op.f('ix_treatment_plan_items_status'), 'treatment_plan_items', ['status'], unique=False)

    # 5. clinical_procedures
    op.create_table(
        'clinical_procedures',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('clinical_record_id', sa.Integer(), nullable=False),
        sa.Column('treatment_plan_item_id', sa.Integer(), nullable=True),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('doctor_id', sa.Integer(), nullable=True),
        sa.Column('tooth_number', sa.Integer(), nullable=True),
        sa.Column('service_id', sa.Integer(), nullable=True),
        sa.Column('procedure_name', sa.String(length=255), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('performed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('performed_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinical_record_id'], ['clinical_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['treatment_plan_item_id'], ['treatment_plan_items.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['service_id'], ['services.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['performed_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_clinical_procedures_id'), 'clinical_procedures', ['id'], unique=False)
    op.create_index(op.f('ix_clinical_procedures_clinic_id'), 'clinical_procedures', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_clinical_procedures_patient_id'), 'clinical_procedures', ['patient_id'], unique=False)
    op.create_index(op.f('ix_clinical_procedures_clinical_record_id'), 'clinical_procedures', ['clinical_record_id'], unique=False)
    op.create_index(op.f('ix_clinical_procedures_treatment_plan_item_id'), 'clinical_procedures', ['treatment_plan_item_id'], unique=False)

    # 6. clinical_notes
    op.create_table(
        'clinical_notes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('clinical_record_id', sa.Integer(), nullable=False),
        sa.Column('author_user_id', sa.Integer(), nullable=False),
        sa.Column('note_type', sa.String(length=50), server_default='GENERAL', nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinical_record_id'], ['clinical_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['author_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_clinical_notes_id'), 'clinical_notes', ['id'], unique=False)
    op.create_index(op.f('ix_clinical_notes_clinic_id'), 'clinical_notes', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_clinical_notes_patient_id'), 'clinical_notes', ['patient_id'], unique=False)
    op.create_index(op.f('ix_clinical_notes_clinical_record_id'), 'clinical_notes', ['clinical_record_id'], unique=False)
    op.create_index(op.f('ix_clinical_notes_note_type'), 'clinical_notes', ['note_type'], unique=False)


def downgrade() -> None:
    op.drop_table('clinical_notes')
    op.drop_table('clinical_procedures')
    op.drop_table('treatment_plan_items')
    op.drop_table('treatment_plans')
    op.drop_table('tooth_findings')
    op.drop_table('clinical_records')
