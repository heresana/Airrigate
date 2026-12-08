from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


# The lag reads all rows for the device first. Only the subsequent strict 30-minute
# check creates gaps; filtering occurs nowhere in this statement.
GAPS_FOR_DEVICE = text(
    """
    WITH ordered AS (
        SELECT
            ts,
            seq,
            lag(ts) OVER (
                PARTITION BY device_id
                ORDER BY ts ASC, seq ASC
            ) AS previous_ts
        FROM readings
        WHERE device_id = :device_id
    )
    SELECT
        previous_ts AS gap_from,
        ts AS gap_to,
        FLOOR(
            EXTRACT(EPOCH FROM (ts - previous_ts)) / 900
        )::integer - 1 AS missing_readings
    FROM ordered
    WHERE previous_ts IS NOT NULL
      AND ts - previous_ts > INTERVAL '30 minutes'
    ORDER BY gap_from ASC, gap_to ASC
    """
)


def get_device_gaps(session: Session, device_id: str) -> list[Row]:
    return list(
        session.execute(
            GAPS_FOR_DEVICE,
            {"device_id": device_id},
        )
    )
