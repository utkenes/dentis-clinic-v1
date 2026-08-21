"""phase9_patient_communications

Revision ID: 004_phase9_patient_communications
Revises: 003_phase8_audit_logs_and_event_keys
Create Date: 2026-08-21 10:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '004_phase9_patient_communications'
down_revision: Union[str, None] = '003_phase8_audit_logs_and_event_keys'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add Phase 9 columns to notifications table
    op.add_column('notifications', sa.Column('channel', sa.String(length=20), server_default='IN_APP', nullable=False))
    op.add_column('notifications', sa.Column('status', sa.String(length=20), server_default='SENT', nullable=False))
    op.add_column('notifications', sa.Column('recipient', sa.String(length=255), nullable=True))
    op.add_column('notifications', sa.Column('attempt_count', sa.Integer(), server_default='1', nullable=False))
    op.add_column('notifications', sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('notifications', sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('notifications', sa.Column('failed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('notifications', sa.Column('failure_reason', sa.String(length=500), nullable=True))
    op.add_column('notifications', sa.Column('provider_message_id', sa.String(length=255), nullable=True))

    op.create_index(op.f('ix_notifications_channel'), 'notifications', ['channel'], unique=False)
    op.create_index(op.f('ix_notifications_status'), 'notifications', ['status'], unique=False)
    op.create_unique_constraint(
        'uq_notifications_clinic_event_channel',
        'notifications',
        ['clinic_id', 'event_key', 'channel']
    )

    # 2. Create patient_preferences table
    op.create_table(
        'patient_preferences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('email_enabled', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('sms_enabled', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('in_app_enabled', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('appointment_reminders_enabled', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('patient_id')
    )
    op.create_index(op.f('ix_patient_preferences_id'), 'patient_preferences', ['id'], unique=False)
    op.create_index(op.f('ix_patient_preferences_patient_id'), 'patient_preferences', ['patient_id'], unique=True)
    op.create_index(op.f('ix_patient_preferences_clinic_id'), 'patient_preferences', ['clinic_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_patient_preferences_clinic_id'), table_name='patient_preferences')
    op.drop_index(op.f('ix_patient_preferences_patient_id'), table_name='patient_preferences')
    op.drop_index(op.f('ix_patient_preferences_id'), table_name='patient_preferences')
    op.drop_table('patient_preferences')

    op.drop_constraint('uq_notifications_clinic_event_channel', 'notifications', type_='unique')
    op.drop_index(op.f('ix_notifications_status'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_channel'), table_name='notifications')
    
    op.drop_column('notifications', 'provider_message_id')
    op.drop_column('notifications', 'failure_reason')
    op.drop_column('notifications', 'failed_at')
    op.drop_column('notifications', 'sent_at')
    op.drop_column('notifications', 'last_attempt_at')
    op.drop_column('notifications', 'attempt_count')
    op.drop_column('notifications', 'recipient')
    op.drop_column('notifications', 'status')
    op.drop_column('notifications', 'channel')
