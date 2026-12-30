from fastapi import APIRouter, Query

from backend.api.main import fetch_rows


router = APIRouter(
    prefix="/api/config-drift",
    tags=["Configuration Drift"]
)


@router.get("/status")
def configuration_status():

    current = fetch_rows("""
        SELECT
            id,
            sample_time,
            device,
            status,
            baseline_hash,
            current_hash,
            differences,
            error_message,

            CASE
                WHEN sample_time >= NOW() - INTERVAL '45 seconds'
                THEN 'FRESH'
                ELSE 'STALE'
            END AS data_freshness

        FROM configuration_samples

        WHERE test_marker = FALSE

        ORDER BY id DESC
        LIMIT 1
    """)

    statistics = fetch_rows("""
        SELECT
            COUNT(*) AS total_changes,

            COUNT(*) FILTER (
                WHERE status = 'DRIFT_DETECTED'
                AND test_marker = FALSE
            ) AS operational_drift_events,

            COUNT(*) FILTER (
                WHERE status = 'DRIFT_DETECTED'
                AND test_marker = TRUE
            ) AS test_drift_events,

            COUNT(*) FILTER (
                WHERE previous_status = 'DRIFT_DETECTED'
                AND status = 'COMPLIANT'
                AND test_marker = FALSE
            ) AS operational_recoveries,

            COUNT(*) FILTER (
                WHERE previous_status = 'DRIFT_DETECTED'
                AND status = 'COMPLIANT'
                AND test_marker = TRUE
            ) AS test_recoveries

        FROM configuration_changes
    """)[0]

    return {
        "current": current[0] if current else None,
        "statistics": statistics
    }


@router.get("/events")
def configuration_events(
    limit: int = Query(default=50, ge=1, le=200),
    test_marker: bool | None = None
):

    query = """
        SELECT
            id,
            sample_time,
            device,
            previous_status,
            status,
            baseline_hash,
            current_hash,
            differences,
            error_message,
            test_marker

        FROM configuration_changes
    """

    params = []

    if test_marker is not None:
        query += " WHERE test_marker = %s"
        params.append(test_marker)

    query += " ORDER BY id DESC LIMIT %s"
    params.append(limit)

    return fetch_rows(query, tuple(params))