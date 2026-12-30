from fastapi import APIRouter, Query
from backend.api.main import fetch_rows


router = APIRouter(
    prefix="/api/snmp-traps",
    tags=["SNMP Traps"]
)


@router.get("/stats")
def snmp_trap_stats():
    rows = fetch_rows("""
        SELECT
            COUNT(*) AS total_traps,

            COUNT(*) FILTER (
                WHERE test_marker = FALSE
            ) AS automatic_traps,

            COUNT(*) FILTER (
                WHERE test_marker = TRUE
            ) AS test_traps,

            COUNT(*) FILTER (
                WHERE severity = 'WARNING'
            ) AS warnings,

            COUNT(*) FILTER (
                WHERE trap_name IN ('coldStart', 'warmStart')
                AND test_marker = FALSE
            ) AS device_restarts,

            COUNT(*) FILTER (
                WHERE received_at >= NOW() - INTERVAL '5 minutes'
            ) AS recent_traps,

            MAX(received_at) AS last_seen

        FROM snmp_trap_events
    """)

    return rows[0]


@router.get("/events")
def snmp_trap_events(
    limit: int = Query(default=50, ge=1, le=200),
    test_marker: bool | None = None
):
    query = """
        SELECT
            id,
            received_at,
            host(source_ip) AS source_ip,
            device,
            trap_oid,
            trap_name,
            severity,
            category,
            test_marker,
            raw_varbinds

        FROM snmp_trap_events
    """

    params = []

    if test_marker is not None:
        query += " WHERE test_marker = %s"
        params.append(test_marker)

    query += " ORDER BY received_at DESC, id DESC LIMIT %s"
    params.append(limit)

    return fetch_rows(query, tuple(params))