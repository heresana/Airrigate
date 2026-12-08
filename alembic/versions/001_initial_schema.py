"""Create initial telemetry schema.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-09
"""

from typing import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "farms",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("timezone", sa.String(length=63), nullable=False),
        sa.Column("gateway_key", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gateway_key"),
    )
    op.create_table(
        "zones",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("area_hectares", sa.Numeric(precision=12, scale=3), nullable=False),
        sa.CheckConstraint("area_hectares > 0", name="ck_zones_area_positive"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.String(length=255), nullable=False),
        sa.Column("zone_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "type IN ('flow_meter', 'soil_moisture')",
            name="ck_devices_type",
        ),
        sa.ForeignKeyConstraint(["zone_id"], ["zones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "readings",
        sa.Column("device_id", sa.String(length=255), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("value", sa.Numeric(precision=12, scale=3), nullable=False),
        sa.CheckConstraint("seq >= 1", name="ck_readings_seq_positive"),
        sa.CheckConstraint("value >= 0", name="ck_readings_value_nonnegative"),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("device_id", "seq", name="pk_readings_device_seq"),
    )
    op.create_index(
        "ix_readings_ts",
        "readings",
        ["ts"],
        unique=False,
    )
    op.create_index(
        "ix_readings_device_ts_seq",
        "readings",
        ["device_id", "ts", "seq"],
        unique=False,
    )
    op.create_table(
        "rejections",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.Integer(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "reason IN ('unknown_device', 'invalid_timestamp', "
            "'future_timestamp', 'out_of_range')",
            name="ck_rejections_reason",
        ),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_rejections_farm_received",
        "rejections",
        ["farm_id", "received_at"],
        unique=False,
    )
    op.create_index(
        "ix_rejections_farm_reason",
        "rejections",
        ["farm_id", "reason"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_rejections_farm_reason", table_name="rejections")
    op.drop_index("ix_rejections_farm_received", table_name="rejections")
    op.drop_table("rejections")
    op.drop_index("ix_readings_device_ts_seq", table_name="readings")
    op.drop_index("ix_readings_ts", table_name="readings")
    op.drop_table("readings")
    op.drop_table("devices")
    op.drop_table("zones")
    op.drop_table("farms")
