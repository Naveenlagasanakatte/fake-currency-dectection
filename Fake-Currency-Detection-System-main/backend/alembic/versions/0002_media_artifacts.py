"""Add media artifacts and scan report/error fields.

Revision ID: 0002_media_artifacts
Revises: 0001_initial_schema
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_media_artifacts"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("scans") as batch:
        batch.add_column(sa.Column("report_location", sa.String(length=255), nullable=True))
        batch.add_column(sa.Column("processing_error", sa.Text(), nullable=True))

    op.create_table(
        "media_artifacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.Integer(), nullable=False),
        sa.Column("artifact_type", sa.String(length=30), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("media_type", sa.String(length=100), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("timestamp_seconds", sa.Float(), nullable=True),
        sa.Column("artifact_metadata", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_media_artifacts_scan_id",
        "media_artifacts",
        ["scan_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_media_artifacts_scan_id", table_name="media_artifacts")
    op.drop_table("media_artifacts")
    with op.batch_alter_table("scans") as batch:
        batch.drop_column("processing_error")
        batch.drop_column("report_location")
