"""Add idempotency identity to rejected readings.

Revision ID: 002_rejection_idempotency
Revises: 001_initial_schema
Create Date: 2026-12-09
"""

from typing import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "002_rejection_idempotency"
down_revision: str | None = "001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "rejections",
        sa.Column("source_identity", sa.String(length=64), nullable=True),
    )
    op.execute(
        "UPDATE rejections "
        "SET source_identity = md5(id::text || ':' || received_at::text)"
    )
    op.alter_column(
        "rejections",
        "source_identity",
        existing_type=sa.String(length=64),
        nullable=False,
    )
    op.create_unique_constraint(
        "uq_rejections_farm_source",
        "rejections",
        ["farm_id", "source_identity"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_rejections_farm_source",
        "rejections",
        type_="unique",
    )
    op.drop_column("rejections", "source_identity")
