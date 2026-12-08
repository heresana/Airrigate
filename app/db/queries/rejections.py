from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


REJECTIONS_FOR_FARM = text(
    """
    SELECT id, received_at, raw_payload, reason
    FROM rejections
    WHERE farm_id = :farm_id
      AND (:reason IS NULL OR reason = :reason)
      AND (:cursor_id IS NULL OR id < :cursor_id)
    ORDER BY id DESC
    LIMIT :limit
    """
)


FARM_EXISTS = text(
    """
    SELECT EXISTS (
        SELECT 1
        FROM farms
        WHERE id = :farm_id
    )
    """
)


def farm_exists(session: Session, farm_id: int) -> bool:
    return bool(
        session.execute(FARM_EXISTS, {"farm_id": farm_id}).scalar_one()
    )


def get_farm_rejections(
    session: Session,
    farm_id: int,
    reason: str | None,
    cursor_id: int | None,
    limit: int,
) -> list[Row]:
    return list(
        session.execute(
            REJECTIONS_FOR_FARM,
            {
                "farm_id": farm_id,
                "reason": reason,
                "cursor_id": cursor_id,
                "limit": limit,
            },
        )
    )
