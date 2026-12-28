"""Phase 23 AI Radiology Scan Archive Persistence Revision

Revision ID: 017_phase23_ai_radiology_scans
Revises: 016_phase21_ai_triage_logs
Create Date: 2026-12-28
"""

from alembic import op
import sqlalchemy as sa

revision = "017_phase23_ai_radiology_scans"
down_revision = "016_phase21_ai_triage_logs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_radiology_scans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clinic_id", sa.Integer(), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.String(length=32), nullable=False),
        sa.Column("source_label", sa.String(length=180), nullable=False),
        sa.Column("modality", sa.String(length=40), nullable=False),
        sa.Column("pipeline_version", sa.String(length=80), nullable=False),
        sa.Column("segmented_crown_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lesion_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("caries_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_icdas_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_pulp_proximity", sa.Float(), nullable=False, server_default="0"),
        sa.Column("overall_risk_level", sa.String(length=20), nullable=False),
        sa.Column("summary_tr", sa.Text(), nullable=False),
        sa.Column("detected_teeth_json", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["clinic_id"], ["clinics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_radiology_scans_clinic_id", "ai_radiology_scans", ["clinic_id"])
    op.create_index("ix_ai_radiology_scans_patient_id", "ai_radiology_scans", ["patient_id"])
    op.create_index(
        "ix_ai_radiology_scans_overall_risk_level",
        "ai_radiology_scans",
        ["overall_risk_level"],
    )


def downgrade():
    op.drop_index("ix_ai_radiology_scans_overall_risk_level", table_name="ai_radiology_scans")
    op.drop_index("ix_ai_radiology_scans_patient_id", table_name="ai_radiology_scans")
    op.drop_index("ix_ai_radiology_scans_clinic_id", table_name="ai_radiology_scans")
    op.drop_table("ai_radiology_scans")
