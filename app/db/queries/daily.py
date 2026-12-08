from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


# This statement converts local date bounds to timestamptz via the farm timezone,
# groups readings by their local calendar day, and calculates completeness in SQL.
DAILY_ZONE_ROLLUP = text(
    """
    WITH local_rows AS (
        SELECT
            d.id AS device_id,
            d.type AS device_type,
            r.value,
            (r.ts AT TIME ZONE f.timezone)::date AS local_date
        FROM readings r
        JOIN devices d ON d.id = r.device_id
        JOIN zones z ON z.id = d.zone_id
        JOIN farms f ON f.id = z.farm_id
        WHERE z.id = :zone_id
          AND r.ts >= (
              CAST(:from_date AS timestamp)
              AT TIME ZONE f.timezone
          )
          AND r.ts < (
              (
                  CAST(:to_date AS timestamp)
                  + INTERVAL '1 day'
              ) AT TIME ZONE f.timezone
          )
    )
    SELECT
        local_date,
        device_id,
        device_type,
        SUM(value) FILTER (WHERE device_type = 'flow_meter') AS water_litres,
        ROUND(AVG(value) FILTER (WHERE device_type = 'soil_moisture')::numeric, 1)
            AS avg_moisture,
        ROUND(MIN(value) FILTER (WHERE device_type = 'soil_moisture')::numeric, 1)
            AS min_moisture,
        ROUND(COUNT(*)::numeric / 96 * 100, 1) AS completeness
    FROM local_rows
    GROUP BY local_date, device_id, device_type
    ORDER BY local_date ASC
    """
)


def get_zone_daily(
    session: Session,
    zone_id: int,
    from_date: str,
    to_date: str,
) -> list[Row]:
    return list(
        session.execute(
            DAILY_ZONE_ROLLUP,
            {
                "zone_id": zone_id,
                "from_date": from_date,
                "to_date": to_date,
            },
        )
    )
