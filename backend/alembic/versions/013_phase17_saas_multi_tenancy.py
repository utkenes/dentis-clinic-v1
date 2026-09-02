"""phase17_saas_multi_tenancy

Revision ID: 013_phase17_saas_multi_tenancy
Revises: 012_phase16_production_readiness
Create Date: 2026-09-02 09:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '013_phase17_saas_multi_tenancy'
down_revision: Union[str, None] = '012_phase16_production_readiness'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add tenant lifecycle & onboarding columns to clinics table
    op.add_column('clinics', sa.Column('subscription_status', sa.String(length=30), nullable=False, server_default='TRIAL'))
    op.add_column('clinics', sa.Column('trial_started_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('trial_ends_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('activated_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('suspended_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('cancellation_reason', sa.String(length=500), nullable=True))
    op.add_column('clinics', sa.Column('retention_expires_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('clinics', sa.Column('onboarding_status', sa.String(length=30), nullable=False, server_default='NOT_STARTED'))
    op.add_column('clinics', sa.Column('onboarding_step', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('clinics', sa.Column('onboarding_completed_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_clinics_subscription_status'), 'clinics', ['subscription_status'], unique=False)

    # 2. Create subscription_plans table
    op.create_table(
        'subscription_plans',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('monthly_price', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('yearly_price', sa.Float(), nullable=True),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='TRY'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_subscription_plans_code'), 'subscription_plans', ['code'], unique=True)
    op.create_index(op.f('ix_subscription_plans_id'), 'subscription_plans', ['id'], unique=False)

    # 3. Create plan_features table
    op.create_table(
        'plan_features',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('feature_key', sa.String(length=100), nullable=False),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.ForeignKeyConstraint(['plan_id'], ['subscription_plans.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('plan_id', 'feature_key', name='uq_plan_feature_key')
    )
    op.create_index(op.f('ix_plan_features_id'), 'plan_features', ['id'], unique=False)
    op.create_index(op.f('ix_plan_features_plan_id'), 'plan_features', ['plan_id'], unique=False)

    # 4. Create plan_limits table
    op.create_table(
        'plan_limits',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('limit_key', sa.String(length=100), nullable=False),
        sa.Column('limit_value', sa.Integer(), nullable=False, server_default='-1'),
        sa.ForeignKeyConstraint(['plan_id'], ['subscription_plans.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('plan_id', 'limit_key', name='uq_plan_limit_key')
    )
    op.create_index(op.f('ix_plan_limits_id'), 'plan_limits', ['id'], unique=False)
    op.create_index(op.f('ix_plan_limits_plan_id'), 'plan_limits', ['plan_id'], unique=False)

    # 5. Create clinic_subscriptions table
    op.create_table(
        'clinic_subscriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='TRIAL'),
        sa.Column('billing_cycle', sa.String(length=20), nullable=False, server_default='MONTHLY'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('current_period_start', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('current_period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('trial_ends_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['plan_id'], ['subscription_plans.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_clinic_subscriptions_clinic_id'), 'clinic_subscriptions', ['clinic_id'], unique=True)
    op.create_index(op.f('ix_clinic_subscriptions_id'), 'clinic_subscriptions', ['id'], unique=False)
    op.create_index(op.f('ix_clinic_subscriptions_plan_id'), 'clinic_subscriptions', ['plan_id'], unique=False)
    op.create_index(op.f('ix_clinic_subscriptions_status'), 'clinic_subscriptions', ['status'], unique=False)

    # 6. Create billing_customers table
    op.create_table(
        'billing_customers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False, server_default='MOCK'),
        sa.Column('provider_customer_id', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_billing_customers_clinic_id'), 'billing_customers', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_billing_customers_id'), 'billing_customers', ['id'], unique=False)
    op.create_index(op.f('ix_billing_customers_provider_customer_id'), 'billing_customers', ['provider_customer_id'], unique=False)

    # 7. Create billing_subscriptions table
    op.create_table(
        'billing_subscriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False, server_default='MOCK'),
        sa.Column('provider_subscription_id', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('current_period_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('current_period_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_billing_subscriptions_clinic_id'), 'billing_subscriptions', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_billing_subscriptions_id'), 'billing_subscriptions', ['id'], unique=False)
    op.create_index(op.f('ix_billing_subscriptions_provider_subscription_id'), 'billing_subscriptions', ['provider_subscription_id'], unique=False)

    # 8. Create billing_webhook_events table
    op.create_table(
        'billing_webhook_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('provider_event_id', sa.String(length=255), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='RECEIVED'),
        sa.Column('payload_hash', sa.String(length=64), nullable=True),
        sa.Column('error_message', sa.String(length=500), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_billing_webhook_events_id'), 'billing_webhook_events', ['id'], unique=False)
    op.create_index(op.f('ix_billing_webhook_events_provider_event_id'), 'billing_webhook_events', ['provider_event_id'], unique=True)

    # 9. Create staff_invitations table
    op.create_table(
        'staff_invitations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('clinic_id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('invited_by_user_id', sa.Integer(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['clinic_id'], ['clinics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invited_by_user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_staff_invitations_clinic_id'), 'staff_invitations', ['clinic_id'], unique=False)
    op.create_index(op.f('ix_staff_invitations_email'), 'staff_invitations', ['email'], unique=False)
    op.create_index(op.f('ix_staff_invitations_id'), 'staff_invitations', ['id'], unique=False)
    op.create_index(op.f('ix_staff_invitations_token_hash'), 'staff_invitations', ['token_hash'], unique=True)


def downgrade() -> None:
    op.drop_table('staff_invitations')
    op.drop_table('billing_webhook_events')
    op.drop_table('billing_subscriptions')
    op.drop_table('billing_customers')
    op.drop_table('clinic_subscriptions')
    op.drop_table('plan_limits')
    op.drop_table('plan_features')
    op.drop_table('subscription_plans')
    op.drop_column('clinics', 'onboarding_completed_at')
    op.drop_column('clinics', 'onboarding_step')
    op.drop_column('clinics', 'onboarding_status')
    op.drop_column('clinics', 'retention_expires_at')
    op.drop_column('clinics', 'cancellation_reason')
    op.drop_column('clinics', 'cancelled_at')
    op.drop_column('clinics', 'suspended_at')
    op.drop_column('clinics', 'activated_at')
    op.drop_column('clinics', 'trial_ends_at')
    op.drop_column('clinics', 'trial_started_at')
    op.drop_column('clinics', 'subscription_status')
