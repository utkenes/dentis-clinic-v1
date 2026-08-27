"""add_registration_code_to_clinics

Revision ID: 006_add_registration_code_to_clinics
Revises: 005_phase11_clinical_domain
Create Date: 2026-08-27 10:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '006_add_registration_code_to_clinics'
down_revision: Union[str, None] = '005_phase11_clinical_domain'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('clinics', sa.Column('registration_code', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_clinics_registration_code'), 'clinics', ['registration_code'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_clinics_registration_code'), table_name='clinics')
    op.drop_column('clinics', 'registration_code')
