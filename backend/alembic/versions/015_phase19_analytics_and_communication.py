"""Phase 19 Analytics and Communication Engine Revision

Revision ID: 015_phase19_analytics_and_communication
Revises: 014_phase18_security_hardening
Create Date: 2026-09-03
"""

from alembic import op
import sqlalchemy as sa

revision = '015_phase19_analytics_and_communication'
down_revision = '014_phase18_security_hardening'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add timezone column to clinics table
    op.add_column('clinics', sa.Column('timezone', sa.String(length=50), nullable=False, server_default='Europe/Istanbul'))

    # 2. Create communication_templates table
    op.create_table(
        'communication_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=True),
        sa.Column('code', sa.String(length=100), nullable=False),
        sa.Column('channel', sa.String(length=20), nullable=False, server_default='EMAIL'),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('body', sa.String(length=2000), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_system', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('clinic_id', 'code', name='uq_comm_templates_clinic_code')
    )
    op.create_index(op.f('ix_communication_templates_id'), 'communication_templates', ['id'], unique=False)
    op.create_index(op.f('ix_communication_templates_clinic_id'), 'communication_templates', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_communication_templates_code'), 'communication_templates', ['code'], unique=False)
    op.create_index(op.f('ix_communication_templates_channel'), 'communication_templates', ['channel'], unique=False)
    op.create_index(op.f('ix_communication_templates_event_type'), 'communication_templates', ['event_type'], unique=False)

    # 3. Create communication_automation_rules table
    op.create_table(
        'communication_automation_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('channel', sa.String(length=20), nullable=False, server_default='EMAIL'),
        sa.Column('template_id', sa.Integer(), nullable=False),
        sa.Column('offset_minutes', sa.Integer(), nullable=False, server_default='1440'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['template_id'], ['communication_templates.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_communication_automation_rules_id'), 'communication_automation_rules', ['id'], unique=False)
    op.create_index(op.f('ix_communication_automation_rules_clinic_id'), 'communication_automation_rules', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_communication_automation_rules_event_type'), 'communication_automation_rules', ['event_type'], unique=False)

    # 4. Create communication_messages table
    op.create_table(
        'communication_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('recall_id', sa.Integer(), nullable=True),
        sa.Column('instruction_id', sa.Integer(), nullable=True),
        sa.Column('template_id', sa.Integer(), nullable=True),
        sa.Column('channel', sa.String(length=20), nullable=False, server_default='EMAIL'),
        sa.Column('event_key', sa.String(length=100), nullable=True),
        sa.Column('recipient_masked', sa.String(length=255), nullable=True),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('body_snapshot', sa.String(length=2000), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='QUEUED'),
        sa.Column('scheduled_for', sa.DateTime(timezone=True), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('failed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('quota_consumed', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('failure_reason', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['recall_id'], ['recalls.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['instruction_id'], ['patient_instructions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['template_id'], ['communication_templates.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('clinic_id', 'event_key', name='uq_comm_messages_clinic_event_key')
    )
    op.create_index(op.f('ix_communication_messages_id'), 'communication_messages', ['id'], unique=False)
    op.create_index(op.f('ix_communication_messages_clinic_id'), 'communication_messages', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_communication_messages_patient_id'), 'communication_messages', ['patient_id'], unique=False)
    op.create_index(op.f('ix_communication_messages_appointment_id'), 'communication_messages', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_communication_messages_recall_id'), 'communication_messages', ['recall_id'], unique=False)
    op.create_index(op.f('ix_communication_messages_instruction_id'), 'communication_messages', ['instruction_id'], unique=False)
    op.create_index(op.f('ix_communication_messages_channel'), 'communication_messages', ['channel'], unique=False)
    op.create_index(op.f('ix_communication_messages_event_key'), 'communication_messages', ['event_key'], unique=False)
    op.create_index(op.f('ix_communication_messages_status'), 'communication_messages', ['status'], unique=False)
    op.create_index(op.f('ix_communication_messages_scheduled_for'), 'communication_messages', ['scheduled_for'], unique=False)
    op.create_index(op.f('ix_communication_messages_processing_started_at'), 'communication_messages', ['processing_started_at'], unique=False)

    # 5. Create communication_attempts table
    op.create_table(
        'communication_attempts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('message_id', sa.Integer(), nullable=False),
        sa.Column('attempt_number', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('provider_message_id', sa.String(length=255), nullable=True),
        sa.Column('error_code', sa.String(length=100), nullable=True),
        sa.Column('error_message_safe', sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(['message_id'], ['communication_messages.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_communication_attempts_id'), 'communication_attempts', ['id'], unique=False)
    op.create_index(op.f('ix_communication_attempts_message_id'), 'communication_attempts', ['message_id'], unique=False)


def downgrade():
    op.drop_table('communication_attempts')
    op.drop_table('communication_messages')
    op.drop_table('communication_automation_rules')
    op.drop_table('communication_templates')
    op.drop_column('clinics', 'timezone')
