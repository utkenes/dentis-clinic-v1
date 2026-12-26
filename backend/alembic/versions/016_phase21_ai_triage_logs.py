"""Phase 21 AI Triage Logs Persistence Revision

Revision ID: 016_phase21_ai_triage_logs
Revises: 015_phase19_analytics_and_communication
Create Date: 2026-12-26
"""

from alembic import op
import sqlalchemy as sa

revision = "016_phase21_ai_triage_logs"
down_revision = "015_phase19_analytics_and_communication"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_triage_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clinic_id", sa.Integer(), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("patient_message", sa.Text(), nullable=False),
        sa.Column("pain_scale", sa.Integer(), nullable=True),
        sa.Column("urgency_score", sa.Integer(), nullable=False),
        sa.Column("triage_level", sa.String(length=40), nullable=False),
        sa.Column("triage_badge_tr", sa.String(length=120), nullable=False),
        sa.Column("recommended_department", sa.String(length=160), nullable=False),
        sa.Column("assistant_reply_tr", sa.Text(), nullable=False),
        sa.Column("red_flags_json", sa.Text(), nullable=True),
        sa.Column("probable_conditions_json", sa.Text(), nullable=True),
        sa.Column("attached_caries_count", sa.Integer(), nullable=True),
        sa.Column("is_reviewed_by_doctor", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("reviewed_by_user_id", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["clinic_id"], ["clinics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_triage_logs_clinic_id", "ai_triage_logs", ["clinic_id"])
    op.create_index("ix_ai_triage_logs_patient_id", "ai_triage_logs", ["patient_id"])
    op.create_index("ix_ai_triage_logs_urgency_score", "ai_triage_logs", ["urgency_score"])


def downgrade():
    op.drop_index("ix_ai_triage_logs_urgency_score", table_name="ai_triage_logs")
    op.drop_index("ix_ai_triage_logs_patient_id", table_name="ai_triage_logs")
    op.drop_index("ix_ai_triage_logs_clinic_id", table_name="ai_triage_logs")
    op.drop_table("ai_triage_logs")
