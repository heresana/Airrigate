from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


# Device lookup is separate from the reading query so a missing device is a 404,
# not an empty successful response.
DEVICE_EXISTS = text(
    """
    SELECT EXISTS (
        SELECT 1
        FROM devices
        WHERE id = :device_id
    )
    """
)


# Window-free keyset query: (ts, seq) is the stable composite order and the cursor
# predicate is applied directly, avoiding OFFSET.
READ_DEVICE_READINGS = text(
    """
    SELECT r.device_id, r.seq, r.ts, r.value
    FROM readings r
    WHERE r.device_id = :device_id
      AND (:from_ts IS NULL OR r.ts >= :from_ts)
      AND (:to_ts IS NULL OR r.ts <= :to_ts)
      AND (
          :cursor_ts IS NULL
          OR (r.ts, r.seq) > (:cursor_ts, :cursor_seq)
      )
    ORDER BY r.ts ASC, r.seq ASC
    LIMIT :limit
    """
)


def device_exists(session: Session, device_id: str) -> bool:
    return bool(
        session.execute(
            DEVICE_EXISTS,
            {"device_id": device_id},
        ).scalar_one()
    )


def get_device_readings(
    session: Session,
    device_id: str,
    from_ts: datetime | None,
    to_ts: datetime | None,
    cursor_ts: datetime | None,
    cursor_seq: int | None,
    limit: int,
) -> list[Row]:
    rows = session.execute(
        READ_DEVICE_READINGS,
        {
            "device_id": device_id,
            "from_ts": from_ts,
            "to_ts": to_ts,
            "cursor_ts": cursor_ts,
            "cursor_seq": cursor_seq,
            "limit": limit,
        },
    )
    return list(rows)
