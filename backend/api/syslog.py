from fastapi import APIRouter, Query

from backend.api.main import fetch_rows


router = APIRouter(
    prefix="/api/syslog",
    tags=["Syslog"]
)


@router.get("/stats")
def syslog_stats():

    query = """
        SELECT
            COUNT(*) AS total_logs,

            COUNT(*) FILTER (
                WHERE severity <= 3
            ) AS errors,

            COUNT(*) FILTER (
                WHERE severity = 4
            ) AS warnings,

            COUNT(DISTINCT device) AS devices,

            COUNT(*) FILTER (
                WHERE received_at >= NOW() - INTERVAL '5 minutes'
            ) AS recent_logs

        FROM syslog_events
    """

    return fetch_rows(query)[0]


@router.get("/events")
def syslog_events(
    limit: int = Query(default=50, ge=1, le=200),
    severity: int | None = Query(
        default=None, ge=0, le=7
    )
):

    query = """
        SELECT
            id,
            received_at,
            host(source_ip) AS source_ip,
            device,
            severity,
            severity_name,
            reported_timestamp,
            tag,
            category,
            message

        FROM syslog_events

        WHERE TRUE
    """

    params = []

    if severity is not None:

        query += " AND severity = %s"

        params.append(severity)

    query += """
        ORDER BY received_at DESC, id DESC
        LIMIT %s
    """

    params.append(limit)

    return fetch_rows(query, tuple(params))


@router.get("/categories")
def syslog_categories():

    query = """
        SELECT
            category,
            COUNT(*) AS event_count

        FROM syslog_events

        GROUP BY category

        ORDER BY event_count DESC
    """

    return fetch_rows(query)