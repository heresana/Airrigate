from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


# Step 1 flags positive readings after a zero or a gap longer than 15 minutes.
# Step 2 assigns island IDs over all rows. Step 3 filters only complete events
# whose start date is in the requested range, so range filtering never truncates events.
IRRIGATION_EVENTS_ZONE = text(
    """
    WITH flow_rows AS (
        SELECT
            r.ts,
            r.value,
            d.id AS device_id,
            f.timezone
        FROM readings r
        JOIN devices d ON d.id = r.device_id
        JOIN zones z ON z.id = d.zone_id
        JOIN farms f ON f.id = z.farm_id
        WHERE z.id = :zone_id
          AND d.type = 'flow_meter'
    ),
    windowed AS (
        SELECT
            flow_rows.*,
            lag(ts) OVER (
                PARTITION BY device_id
                ORDER BY ts ASC
            ) AS previous_ts,
            lag(value) OVER (
                PARTITION BY device_id
                ORDER BY ts ASC
            ) AS previous_value
        FROM flow_rows
    ),
    flagged AS (
        SELECT
            *,
            CASE
                WHEN value > 0
                 AND (
                     previous_ts IS NULL
                     OR previous_value <= 0
                     OR ts - previous_ts > INTERVAL '15 minutes'
                 )
                THEN 1
                ELSE 0
            END AS starts_event
        FROM windowed
    ),
    assigned AS (
        SELECT
            *,
            SUM(starts_event) OVER (
                PARTITION BY device_id
                ORDER BY ts ASC
                ROWS UNBOUNDED PRECEDING
            ) AS event_id
        FROM flagged
    ),
    complete_events AS (
        SELECT
            device_id,
            timezone,
            event_id,
            MIN(ts) AS event_start,
            MAX(ts) AS event_end,
            COUNT(*) AS reading_count,
            SUM(value) AS total_litres
        FROM assigned
        WHERE value > 0
        GROUP BY device_id, timezone, event_id
    )
    SELECT
        event_start AS start_ts,
        event_end AS end_ts,
        reading_count AS readings,
        total_litres
    FROM complete_events
    WHERE (
        (event_start AT TIME ZONE timezone)::date
    ) BETWEEN CAST(:from_date AS date) AND CAST(:to_date AS date)
    ORDER BY event_start ASC
    """
)


def get_zone_events(
    session: Session,
    zone_id: int,
    from_date: str,
    to_date: str,
) -> list[Row]:
    return list(
        session.execute(
            IRRIGATION_EVENTS_ZONE,
            {
                "zone_id": zone_id,
                "from_date": from_date,
                "to_date": to_date,
            },
        )
    )
