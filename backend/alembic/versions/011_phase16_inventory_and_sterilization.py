"""phase16_inventory_and_sterilization

Revision ID: 011_phase16_inventory_and_sterilization
Revises: 010_phase15_clinic_operations
Create Date: 2026-09-01 10:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '011_phase16_inventory_and_sterilization'
down_revision: Union[str, None] = '010_phase15_clinic_operations'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create Enums
    inventory_category = sa.Enum(
        'ANESTHETIC', 'COMPOSITE', 'BONDING', 'CEMENT', 'IMPLANT_COMPONENT',
        'ENDODONTIC', 'DISPOSABLE', 'PPE', 'IMPRESSION_MATERIAL', 'PROPHY', 'SURGICAL', 'OTHER',
        name='inventorycategory'
    )
    inventory_unit = sa.Enum(
        'PIECE', 'BOX', 'PACK', 'ML', 'GRAM', 'CARTRIDGE', 'SYRINGE', 'BOTTLE', 'SET', 'OTHER',
        name='inventoryunit'
    )
    stock_movement_type = sa.Enum(
        'STOCK_IN', 'USAGE', 'ADJUSTMENT_IN', 'ADJUSTMENT_OUT', 'WASTE', 'EXPIRED', 'RETURN',
        name='stockmovementtype'
    )
    instrument_set_status = sa.Enum(
        'STERILE_READY', 'IN_USE', 'USED_DIRTY', 'AWAITING_STERILIZATION', 'STERILIZING', 'OUT_OF_SERVICE',
        name='instrumentsetstatus'
    )
    sterilization_cycle_status = sa.Enum(
        'PLANNED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED',
        name='sterilizationcyclestatus'
    )

    # 2. Table: inventory_items
    op.create_table(
        'inventory_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('sku', sa.String(length=100), nullable=True),
        sa.Column('category', inventory_category, nullable=False, server_default='OTHER'),
        sa.Column('unit', inventory_unit, nullable=False, server_default='PIECE'),
        sa.Column('minimum_stock_level', sa.Float(), nullable=True),
        sa.Column('current_stock', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('tracks_lot', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('tracks_expiration', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_inventory_items_id'), 'inventory_items', ['id'], unique=False)
    op.create_index(op.f('ix_inventory_items_clinic_id'), 'inventory_items', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_inventory_items_sku'), 'inventory_items', ['sku'], unique=False)
    op.create_index(op.f('ix_inventory_items_category'), 'inventory_items', ['category'], unique=False)
    op.create_index(op.f('ix_inventory_items_is_active'), 'inventory_items', ['is_active'], unique=False)

    # 3. Table: inventory_lots
    op.create_table(
        'inventory_lots',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('inventory_item_id', sa.Integer(), nullable=False),
        sa.Column('lot_number', sa.String(length=100), nullable=False),
        sa.Column('expiration_date', sa.Date(), nullable=True),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('current_stock', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_inventory_lots_id'), 'inventory_lots', ['id'], unique=False)
    op.create_index(op.f('ix_inventory_lots_clinic_id'), 'inventory_lots', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_inventory_lots_inventory_item_id'), 'inventory_lots', ['inventory_item_id'], unique=False)
    op.create_index(op.f('ix_inventory_lots_lot_number'), 'inventory_lots', ['lot_number'], unique=False)
    op.create_index(op.f('ix_inventory_lots_expiration_date'), 'inventory_lots', ['expiration_date'], unique=False)
    op.create_index(op.f('ix_inventory_lots_is_active'), 'inventory_lots', ['is_active'], unique=False)

    # 4. Table: stock_movements
    op.create_table(
        'stock_movements',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('inventory_item_id', sa.Integer(), nullable=False),
        sa.Column('lot_id', sa.Integer(), nullable=True),
        sa.Column('movement_type', stock_movement_type, nullable=False),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('reason', sa.String(length=500), nullable=True),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('procedure_id', sa.Integer(), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['lot_id'], ['inventory_lots.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_stock_movements_id'), 'stock_movements', ['id'], unique=False)
    op.create_index(op.f('ix_stock_movements_clinic_id'), 'stock_movements', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_stock_movements_inventory_item_id'), 'stock_movements', ['inventory_item_id'], unique=False)
    op.create_index(op.f('ix_stock_movements_lot_id'), 'stock_movements', ['lot_id'], unique=False)
    op.create_index(op.f('ix_stock_movements_movement_type'), 'stock_movements', ['movement_type'], unique=False)
    op.create_index(op.f('ix_stock_movements_appointment_id'), 'stock_movements', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_stock_movements_procedure_id'), 'stock_movements', ['procedure_id'], unique=False)
    op.create_index(op.f('ix_stock_movements_created_at'), 'stock_movements', ['created_at'], unique=False)

    # 5. Table: procedure_material_usages
    op.create_table(
        'procedure_material_usages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=True),
        sa.Column('procedure_id', sa.Integer(), nullable=True),
        sa.Column('inventory_item_id', sa.Integer(), nullable=False),
        sa.Column('lot_id', sa.Integer(), nullable=True),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('recorded_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['lot_id'], ['inventory_lots.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['recorded_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_procedure_material_usages_id'), 'procedure_material_usages', ['id'], unique=False)
    op.create_index(op.f('ix_procedure_material_usages_clinic_id'), 'procedure_material_usages', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_procedure_material_usages_patient_id'), 'procedure_material_usages', ['patient_id'], unique=False)
    op.create_index(op.f('ix_procedure_material_usages_appointment_id'), 'procedure_material_usages', ['appointment_id'], unique=False)
    op.create_index(op.f('ix_procedure_material_usages_procedure_id'), 'procedure_material_usages', ['procedure_id'], unique=False)
    op.create_index(op.f('ix_procedure_material_usages_inventory_item_id'), 'procedure_material_usages', ['inventory_item_id'], unique=False)

    # 6. Table: instrument_sets
    op.create_table(
        'instrument_sets',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('code', sa.String(length=100), nullable=False),
        sa.Column('set_type', sa.String(length=100), nullable=True),
        sa.Column('status', instrument_set_status, nullable=False, server_default='AWAITING_STERILIZATION'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_instrument_sets_id'), 'instrument_sets', ['id'], unique=False)
    op.create_index(op.f('ix_instrument_sets_clinic_id'), 'instrument_sets', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_instrument_sets_code'), 'instrument_sets', ['code'], unique=False)
    op.create_index(op.f('ix_instrument_sets_status'), 'instrument_sets', ['status'], unique=False)
    op.create_index(op.f('ix_instrument_sets_is_active'), 'instrument_sets', ['is_active'], unique=False)

    # 7. Table: instrument_set_usages
    op.create_table(
        'instrument_set_usages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('instrument_set_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=False),
        sa.Column('procedure_id', sa.Integer(), nullable=True),
        sa.Column('used_by_doctor_id', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['instrument_set_id'], ['instrument_sets.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['procedure_id'], ['clinical_procedures.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['used_by_doctor_id'], ['doctors.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_instrument_set_usages_id'), 'instrument_set_usages', ['id'], unique=False)
    op.create_index(op.f('ix_instrument_set_usages_clinic_id'), 'instrument_set_usages', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_instrument_set_usages_instrument_set_id'), 'instrument_set_usages', ['instrument_set_id'], unique=False)
    op.create_index(op.f('ix_instrument_set_usages_patient_id'), 'instrument_set_usages', ['patient_id'], unique=False)
    op.create_index(op.f('ix_instrument_set_usages_appointment_id'), 'instrument_set_usages', ['appointment_id'], unique=False)

    # 8. Table: sterilization_cycles
    op.create_table(
        'sterilization_cycles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('cycle_code', sa.String(length=100), nullable=False),
        sa.Column('device_name', sa.String(length=255), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sterilization_cycle_status, nullable=False, server_default='PLANNED'),
        sa.Column('created_by_user_id', sa.Integer(), nullable=True),
        sa.Column('verified_by_user_id', sa.Integer(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['verified_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_sterilization_cycles_id'), 'sterilization_cycles', ['id'], unique=False)
    op.create_index(op.f('ix_sterilization_cycles_clinic_id'), 'sterilization_cycles', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_sterilization_cycles_cycle_code'), 'sterilization_cycles', ['cycle_code'], unique=False)
    op.create_index(op.f('ix_sterilization_cycles_status'), 'sterilization_cycles', ['status'], unique=False)

    # 9. Table: sterilization_cycle_items
    op.create_table(
        'sterilization_cycle_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('sterilization_cycle_id', sa.Integer(), nullable=False),
        sa.Column('instrument_set_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sterilization_cycle_id'], ['sterilization_cycles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['instrument_set_id'], ['instrument_sets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_sterilization_cycle_items_id'), 'sterilization_cycle_items', ['id'], unique=False)
    op.create_index(op.f('ix_sterilization_cycle_items_clinic_id'), 'sterilization_cycle_items', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_sterilization_cycle_items_sterilization_cycle_id'), 'sterilization_cycle_items', ['sterilization_cycle_id'], unique=False)
    op.create_index(op.f('ix_sterilization_cycle_items_instrument_set_id'), 'sterilization_cycle_items', ['instrument_set_id'], unique=False)


def downgrade() -> None:
    op.drop_table('sterilization_cycle_items')
    op.drop_table('sterilization_cycles')
    op.drop_table('instrument_set_usages')
    op.drop_table('instrument_sets')
    op.drop_table('procedure_material_usages')
    op.drop_table('stock_movements')
    op.drop_table('inventory_lots')
    op.drop_table('inventory_items')
