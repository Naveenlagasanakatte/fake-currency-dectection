"""Create initial scan, analysis and feature tables.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-09
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.String(length=36), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("media_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("detected_denomination", sa.String(length=20), nullable=False),
        sa.Column("overall_result", sa.String(length=30), nullable=True),
        sa.Column("processing_status", sa.String(length=30), nullable=False),
        sa.Column("processing_duration", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scans_id", "scans", ["id"], unique=False)
    op.create_index("ix_scans_scan_id", "scans", ["scan_id"], unique=True)

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.Integer(), nullable=False),
        sa.Column("analysis_summary", sa.Text(), nullable=True),
        sa.Column("total_features", sa.Integer(), nullable=False),
        sa.Column("passed_features", sa.Integer(), nullable=False),
        sa.Column("failed_features", sa.Integer(), nullable=False),
        sa.Column("inconclusive_features", sa.Integer(), nullable=False),
        sa.Column("result_metadata", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scan_id"),
    )

    op.create_table(
        "feature_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.Integer(), nullable=False),
        sa.Column("feature_name", sa.String(length=100), nullable=False),
        sa.Column("feature_status", sa.String(length=30), nullable=False),
        sa.Column("average_ssim", sa.Float(), nullable=True),
        sa.Column("maximum_ssim", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_feature_results_analysis_id",
        "feature_results",
        ["analysis_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_feature_results_analysis_id",
        table_name="feature_results",
    )
    op.drop_table("feature_results")
    op.drop_table("analysis_results")
    op.drop_index("ix_scans_scan_id", table_name="scans")
    op.drop_index("ix_scans_id", table_name="scans")
    op.drop_table("scans")
