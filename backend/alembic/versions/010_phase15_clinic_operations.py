"""phase15_clinic_operations

Revision ID: 010_phase15_clinic_operations
Revises: 009_phase14_clinical_workflows
Create Date: 2026-08-31 16:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '010_phase15_clinic_operations'
down_revision: Union[str, None] = '009_phase14_clinical_workflows'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Safely extend Postgres Enum values if running on PostgreSQL
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # In PostgreSQL ALTER TYPE ADD VALUE cannot run inside a multi-statement transaction block
        # We execute each ADD VALUE safely
        with op.get_context().autocommit_block():
            bind.execute(sa.text("ALTER TYPE appointmentstatus ADD VALUE IF NOT EXISTS 'ARRIVED';"))
            bind.execute(sa.text("ALTER TYPE appointmentstatus ADD VALUE IF NOT EXISTS 'WAITING';"))
            bind.execute(sa.text("ALTER TYPE appointmentstatus ADD VALUE IF NOT EXISTS 'IN_TREATMENT';"))

    # 2. Create treatment_rooms table
    op.create_table(
        'treatment_rooms',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=True),
        sa.Column('room_type', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('notes', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_treatment_rooms_id'), 'treatment_rooms', ['id'], unique=False)
    op.create_index(op.f('ix_treatment_rooms_clinic_id'), 'treatment_rooms', ['clinic_id'], unique=False)

    # 3. Add Phase 15 Operational Fields to appointments
    op.add_column('appointments', sa.Column('treatment_room_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_appointments_treatment_room_id', 'appointments', 'treatment_rooms', ['treatment_room_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_appointments_treatment_room_id'), 'appointments', ['treatment_room_id'], unique=False)

    op.add_column('appointments', sa.Column('arrived_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('appointments', sa.Column('checked_in_by_user_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_appointments_checked_in_by_user_id', 'appointments', 'users', ['checked_in_by_user_id'], ['id'], ondelete='SET NULL')

    op.add_column('appointments', sa.Column('arrival_note', sa.String(length=500), nullable=True))
    op.add_column('appointments', sa.Column('waiting_started_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('appointments', sa.Column('treatment_started_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('appointments', sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True))

    op.add_column('appointments', sa.Column('cancellation_reason', sa.String(length=500), nullable=True))
    op.add_column('appointments', sa.Column('cancelled_by_user_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_appointments_cancelled_by_user_id', 'appointments', 'users', ['cancelled_by_user_id'], ['id'], ondelete='SET NULL')

    op.add_column('appointments', sa.Column('no_show_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('appointments', sa.Column('no_show_note', sa.String(length=500), nullable=True))
    op.add_column('appointments', sa.Column('marked_no_show_by_user_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_appointments_marked_no_show_by_user_id', 'appointments', 'users', ['marked_no_show_by_user_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_appointments_marked_no_show_by_user_id', 'appointments', type_='foreignkey')
    op.drop_column('appointments', 'marked_no_show_by_user_id')
    op.drop_column('appointments', 'no_show_note')
    op.drop_column('appointments', 'no_show_at')

    op.drop_constraint('fk_appointments_cancelled_by_user_id', 'appointments', type_='foreignkey')
    op.drop_column('appointments', 'cancelled_by_user_id')
    op.drop_column('appointments', 'cancellation_reason')

    op.drop_column('appointments', 'completed_at')
    op.drop_column('appointments', 'treatment_started_at')
    op.drop_column('appointments', 'waiting_started_at')
    op.drop_column('appointments', 'arrival_note')
    op.drop_constraint('fk_appointments_checked_in_by_user_id', 'appointments', type_='foreignkey')
    op.drop_column('appointments', 'checked_in_by_user_id')
    op.drop_column('appointments', 'arrived_at')

    op.drop_index(op.f('ix_appointments_treatment_room_id'), table_name='appointments')
    op.drop_constraint('fk_appointments_treatment_room_id', 'appointments', type_='foreignkey')
    op.drop_column('appointments', 'treatment_room_id')

    op.drop_index(op.f('ix_treatment_rooms_clinic_id'), table_name='treatment_rooms')
    op.drop_index(op.f('ix_treatment_rooms_id'), table_name='treatment_rooms')
    op.drop_table('treatment_rooms')
