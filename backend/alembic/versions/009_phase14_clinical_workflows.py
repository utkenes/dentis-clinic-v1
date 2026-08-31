"""phase14_clinical_workflows

Revision ID: 009_phase14_clinical_workflows
Revises: 008_phase13_patient_intake_documents_and_consent
Create Date: 2026-08-31 14:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '009_phase14_clinical_workflows'
down_revision: Union[str, None] = '008_phase13_patient_intake_documents_and_consent'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enums
    prescription_status_enum = sa.Enum('DRAFT', 'ISSUED', 'CANCELLED', name='prescriptionstatus')

    lab_job_type_enum = sa.Enum(
        'CROWN', 'BRIDGE', 'VENEER', 'DENTURE', 'PARTIAL_DENTURE',
        'IMPLANT_PROSTHESIS', 'INLAY_ONLAY', 'NIGHT_GUARD', 'RETAINER', 'OTHER',
        name='labjobtype'
    )

    lab_job_status_enum = sa.Enum(
        'DRAFT', 'READY_TO_SEND', 'SENT_TO_LAB', 'IN_PROGRESS',
        'RETURNED_TO_CLINIC', 'QUALITY_CHECK', 'READY_FOR_PATIENT',
        'DELIVERED', 'REWORK_REQUIRED', 'CANCELLED',
        name='labjobstatus'
    )

    recall_type_enum = sa.Enum(
        'ROUTINE_CHECKUP', 'POST_EXTRACTION', 'POST_IMPLANT', 'SUTURE_REMOVAL',
        'ROOT_CANAL_FOLLOWUP', 'PERIODONTAL_REVIEW', 'PROSTHETIC_TRIAL',
        'PROSTHETIC_CONTROL', 'HYGIENE_RECALL', 'CUSTOM',
        name='recalltype'
    )

    recall_status_enum = sa.Enum('OPEN', 'CONTACTED', 'SCHEDULED', 'COMPLETED', 'CANCELLED', name='recallstatus')

    task_status_enum = sa.Enum('OPEN', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED', name='taskstatus')

    priority_level_enum = sa.Enum('LOW', 'NORMAL', 'HIGH', 'URGENT', name='prioritylevel')

    # 2. Table: prescriptions
    op.create_table(
        'prescriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('doctor_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('status', prescription_status_enum, server_default='DRAFT', nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('issued_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_prescriptions_clinic_id'), 'prescriptions', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_prescriptions_doctor_id'), 'prescriptions', ['doctor_id'], unique=False)
    op.create_index(op.f('ix_prescriptions_patient_id'), 'prescriptions', ['patient_id'], unique=False)
    op.create_index(op.f('ix_prescriptions_status'), 'prescriptions', ['status'], unique=False)

    # 3. Table: prescription_items
    op.create_table(
        'prescription_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('prescription_id', sa.Integer(), nullable=False),
        sa.Column('medication_name', sa.String(length=255), nullable=False),
        sa.Column('dosage', sa.String(length=100), nullable=False),
        sa.Column('route', sa.String(length=100), nullable=True),
        sa.Column('frequency', sa.String(length=100), nullable=False),
        sa.Column('duration', sa.String(length=100), nullable=False),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['prescription_id'], ['prescriptions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_prescription_items_prescription_id'), 'prescription_items', ['prescription_id'], unique=False)

    # 4. Table: post_treatment_instruction_templates
    op.create_table(
        'post_treatment_instruction_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('procedure_type', sa.String(length=100), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_post_treatment_instruction_templates_clinic_id'), 'post_treatment_instruction_templates', ['clinic_id'], unique=False)

    # 5. Table: patient_instructions
    op.create_table(
        'patient_instructions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('doctor_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('procedure_id', sa.Integer(), nullable=True),
        sa.Column('template_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('content_snapshot', sa.Text(), nullable=False),
        sa.Column('issued_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['template_id'], ['post_treatment_instruction_templates.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_patient_instructions_clinic_id'), 'patient_instructions', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_patient_instructions_patient_id'), 'patient_instructions', ['patient_id'], unique=False)

    # 6. Table: dental_labs
    op.create_table(
        'dental_labs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('contact_name', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_dental_labs_clinic_id'), 'dental_labs', ['clinic_id'], unique=False)

    # 7. Table: lab_jobs
    op.create_table(
        'lab_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('doctor_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('treatment_plan_id', sa.Integer(), nullable=True),
        sa.Column('procedure_id', sa.Integer(), nullable=True),
        sa.Column('lab_id', sa.Integer(), nullable=True),
        sa.Column('job_type', lab_job_type_enum, nullable=False),
        sa.Column('status', lab_job_status_enum, server_default='DRAFT', nullable=False),
        sa.Column('tooth_numbers', sa.String(length=100), nullable=True),
        sa.Column('material', sa.String(length=100), nullable=True),
        sa.Column('shade', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expected_return_date', sa.Date(), nullable=True),
        sa.Column('returned_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['treatment_plan_id'], ['treatment_plans.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['lab_id'], ['dental_labs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_lab_jobs_clinic_id'), 'lab_jobs', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_lab_jobs_doctor_id'), 'lab_jobs', ['doctor_id'], unique=False)
    op.create_index(op.f('ix_lab_jobs_patient_id'), 'lab_jobs', ['patient_id'], unique=False)
    op.create_index(op.f('ix_lab_jobs_status'), 'lab_jobs', ['status'], unique=False)

    # 8. Table: recalls
    op.create_table(
        'recalls',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('doctor_id', sa.Integer(), nullable=True),
        sa.Column('source_appointment_id', sa.Integer(), nullable=True),
        sa.Column('source_procedure_id', sa.Integer(), nullable=True),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('recall_type', recall_type_enum, server_default='ROUTINE_CHECKUP', nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('status', recall_status_enum, server_default='OPEN', nullable=False),
        sa.Column('priority', priority_level_enum, server_default='NORMAL', nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['completed_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_recalls_clinic_id'), 'recalls', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_recalls_due_date'), 'recalls', ['due_date'], unique=False)
    op.create_index(op.f('ix_recalls_patient_id'), 'recalls', ['patient_id'], unique=False)
    op.create_index(op.f('ix_recalls_status'), 'recalls', ['status'], unique=False)

    # 9. Table: clinical_tasks
    op.create_table(
        'clinical_tasks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=True),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('doctor_id', sa.Integer(), nullable=True),
        sa.Column('lab_job_id', sa.Integer(), nullable=True),
        sa.Column('assigned_user_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', task_status_enum, server_default='OPEN', nullable=False),
        sa.Column('priority', priority_level_enum, server_default='NORMAL', nullable=False),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['lab_job_id'], ['lab_jobs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['assigned_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_clinical_tasks_assigned_user_id'), 'clinical_tasks', ['assigned_user_id'], unique=False)
    op.create_index(op.f('ix_clinical_tasks_clinic_id'), 'clinical_tasks', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_clinical_tasks_status'), 'clinical_tasks', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('clinical_tasks')
    op.drop_table('recalls')
    op.drop_table('lab_jobs')
    op.drop_table('dental_labs')
    op.drop_table('patient_instructions')
    op.drop_table('post_treatment_instruction_templates')
    op.drop_table('prescription_items')
    op.drop_table('prescriptions')

    sa.Enum(name='prioritylevel').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='taskstatus').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='recallstatus').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='recalltype').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='labjobstatus').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='labjobtype').drop(op.get_bind(), checkfirst=False)
    sa.Enum(name='prescriptionstatus').drop(op.get_bind(), checkfirst=False)
