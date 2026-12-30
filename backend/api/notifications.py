from fastapi import APIRouter, Query, HTTPException

from backend.api.main import fetch_rows
from backend.database.connection import connect_database


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"]
)


@router.get("/stats")
def notification_stats():

    query = """
        SELECT
            COUNT(*) AS total,

            COUNT(*) FILTER (
                WHERE acknowledged_at IS NULL
            ) AS unread

        FROM security_notifications
    """

    return fetch_rows(query)[0]


@router.get("")
def get_notifications(
    limit: int = Query(default=20, ge=1, le=100)
):

    query = """
        SELECT
            id,
            category,
            priority,
            title,
            message,
            observed_at,
            created_at,
            acknowledged_at,
            details

        FROM security_notifications

        ORDER BY created_at DESC

        LIMIT %s
    """

    return fetch_rows(query, (limit,))


@router.post("/{notification_id}/acknowledge")
def acknowledge_notification(notification_id: int):

    query = """
        UPDATE security_notifications

        SET acknowledged_at = COALESCE(
            acknowledged_at,
            NOW()
        )

        WHERE id = %s

        RETURNING id
    """

    with connect_database() as conn:

        with conn.cursor() as cursor:

            cursor.execute(
                query,
                (notification_id,)
            )

            result = cursor.fetchone()

        conn.commit()

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return {
        "notification_id": notification_id,
        "status": "acknowledged"
    }