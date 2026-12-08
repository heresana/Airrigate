from datetime import datetime
import hashlib
import json

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Device, Farm, Reading, Rejection, Zone
from app.services.validation import ValidatedReading


def get_gateway_farm_id(session: Session, gateway_key: str) -> int | None:
    return session.scalar(select(Farm.id).where(Farm.gateway_key == gateway_key))


def get_known_devices(session: Session, farm_id: int) -> dict[str, str]:
    rows = session.execute(
        select(Device.id, Device.type)
        .join(Zone, Device.zone_id == Zone.id)
        .where(Zone.farm_id == farm_id)
    )
    return {device_id: device_type for device_id, device_type in rows}


def insert_valid_readings(
    session: Session,
    readings: list[ValidatedReading],
) -> int:
    if not readings:
        return 0

    ordered = sorted(
        readings,
        key=lambda reading: (reading.device_id, reading.seq, reading.ts),
    )
    statement = (
        insert(Reading)
        .values(
            [
                {
                    "device_id": reading.device_id,
                    "seq": reading.seq,
                    "ts": reading.ts,
                    "value": reading.value,
                }
                for reading in ordered
            ]
        )
        .on_conflict_do_nothing(index_elements=["device_id", "seq"])
        .returning(Reading.device_id)
    )
    return len(session.execute(statement).all())


def insert_rejections(
    session: Session,
    farm_id: int,
    received_at: datetime,
    rejections: list[tuple[int, dict[str, object], str]],
) -> None:
    if not rejections:
        return
    values = [
        {
            "farm_id": farm_id,
            "received_at": received_at,
            "raw_payload": raw_payload,
            "reason": reason,
            "source_identity": hashlib.sha256(
                (
                    str(index)
                    + ":"
                    + json.dumps(
                        raw_payload,
                        sort_keys=True,
                        separators=(",", ":"),
                        default=str,
                    )
                ).encode("utf-8")
            ).hexdigest(),
        }
        for index, raw_payload, reason in rejections
    ]
    statement = (
        insert(Rejection)
        .values(values)
        .on_conflict_do_nothing(
            index_elements=["farm_id", "source_identity"],
        )
    )
    session.execute(statement)
