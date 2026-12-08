from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    PrimaryKeyConstraint,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Farm(Base):
    __tablename__ = "farms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    timezone: Mapped[str] = mapped_column(String(63), nullable=False)
    gateway_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    zones: Mapped[list["Zone"]] = relationship(back_populates="farm")
    rejections: Mapped[list["Rejection"]] = relationship(back_populates="farm")


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    area_hectares: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)

    farm: Mapped[Farm] = relationship(back_populates="zones")
    devices: Mapped[list["Device"]] = relationship(back_populates="zone")

    __table_args__ = (
        CheckConstraint("area_hectares > 0", name="ck_zones_area_positive"),
    )


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    zone_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("zones.id", ondelete="CASCADE"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(String(32), nullable=False)

    zone: Mapped[Zone] = relationship(back_populates="devices")
    readings: Mapped[list["Reading"]] = relationship(back_populates="device")

    __table_args__ = (
        CheckConstraint(
            "type IN ('flow_meter', 'soil_moisture')",
            name="ck_devices_type",
        ),
    )


class Reading(Base):
    __tablename__ = "readings"
    __table_args__ = (
        PrimaryKeyConstraint("device_id", "seq", name="pk_readings_device_seq"),
        CheckConstraint("seq >= 1", name="ck_readings_seq_positive"),
        CheckConstraint("value >= 0", name="ck_readings_value_nonnegative"),
        Index("ix_readings_ts", "ts"),
        Index("ix_readings_device_ts_seq", "device_id", "ts", "seq"),
    )

    device_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    value: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)

    device: Mapped[Device] = relationship(back_populates="readings")


class Rejection(Base):
    __tablename__ = "rejections"
    __table_args__ = (
        Index("ix_rejections_farm_received", "farm_id", "received_at"),
        Index("ix_rejections_farm_reason", "farm_id", "reason"),
        UniqueConstraint(
            "farm_id",
            "source_identity",
            name="uq_rejections_farm_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=False,
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    source_identity: Mapped[str] = mapped_column(String(64), nullable=False)

    farm: Mapped[Farm] = relationship(back_populates="rejections")
