"""phase12_doctor_portal_and_time_off

Revision ID: 007_phase12_doctor_portal_and_time_off
Revises: 006_add_registration_code_to_clinics
Create Date: 2026-08-28 14:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '007_phase12_doctor_portal_and_time_off'
down_revision: Union[str, None] = '006_add_registration_code_to_clinics'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 0. Ensure userrole enum includes DOCTOR value
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'DOCTOR'")

    # 1. Add user_id column to doctors table
    with op.batch_alter_table('doctors', schema=None) as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key('fk_doctors_user_id_users', 'users', ['user_id'], ['id'], ondelete='SET NULL')
        batch_op.create_index(batch_op.f('ix_doctors_user_id'), ['user_id'], unique=True)

    # 2. Add time-off status and metadata to doctor_time_off table
    time_off_status_enum = sa.Enum('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED', name='timeoffstatus')
    time_off_status_enum.create(op.get_bind(), checkfirst=True)

    with op.batch_alter_table('doctor_time_off', schema=None) as batch_op:
        batch_op.add_column(sa.Column('status', time_off_status_enum, server_default='PENDING', nullable=False))
        batch_op.add_column(sa.Column('reviewed_by_user_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('rejection_reason', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True))
        batch_op.create_foreign_key('fk_doctor_time_off_reviewed_by_user_id_users', 'users', ['reviewed_by_user_id'], ['id'], ondelete='SET NULL')
        batch_op.create_index(batch_op.f('ix_doctor_time_off_status'), ['status'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('doctor_time_off', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_doctor_time_off_status'))
        batch_op.drop_constraint('fk_doctor_time_off_reviewed_by_user_id_users', type_='foreignkey')
        batch_op.drop_column('updated_at')
        batch_op.drop_column('created_at')
        batch_op.drop_column('rejection_reason')
        batch_op.drop_column('reviewed_at')
        batch_op.drop_column('reviewed_by_user_id')
        batch_op.drop_column('status')

    with op.batch_alter_table('doctors', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_doctors_user_id'))
        batch_op.drop_constraint('fk_doctors_user_id_users', type_='foreignkey')
        batch_op.drop_column('user_id')
