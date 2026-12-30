from fastapi import APIRouter, Query, HTTPException

from backend.api.main import fetch_rows


router = APIRouter(
    prefix="/api/security",
    tags=["Security"]
)


@router.get("/stats")
def security_stats():

    query = """
        SELECT
            COUNT(*) AS total_alerts,

            COUNT(*) FILTER (
                WHERE correlation_status = 'DETECTED_AND_BLOCKED'
            ) AS blocked,

            COUNT(*) FILTER (
                WHERE correlation_status = 'DETECTED_AND_ALLOWED'
            ) AS allowed,

            COUNT(*) FILTER (
                WHERE correlation_status = 'UNMATCHED'
            ) AS unmatched,

            COUNT(*) FILTER (
                WHERE correlation_status = 'AMBIGUOUS'
            ) AS ambiguous,

            COUNT(DISTINCT source_ip) AS unique_sources,

            COUNT(DISTINCT signature_id) AS unique_signatures,

            COUNT(*) FILTER (
                WHERE event_time >= NOW() - INTERVAL '5 minutes'
            ) AS recent_alerts

        FROM ids_firewall_correlation
    """

    return fetch_rows(query)[0]


@router.get("/alerts")
def security_alerts(
    limit: int = Query(default=50, ge=1, le=500),
    status: str | None = None
):

    valid_statuses = {
        "DETECTED_AND_BLOCKED",
        "DETECTED_AND_ALLOWED",
        "UNMATCHED",
        "AMBIGUOUS",
        "UNKNOWN"
    }

    if status is not None and status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid correlation status"
        )

    query = """
        SELECT
            alert_id,
            event_time,
            host(source_ip) AS source_ip,
            host(destination_ip) AS destination_ip,
            source_port,
            destination_port,
            protocol,
            signature_id,
            signature,
            severity,
            firewall_event_id,
            firewall_action,
            correlation_status

        FROM ids_firewall_correlation
    """

    params = []

    if status is not None:
        query += " WHERE correlation_status = %s"
        params.append(status)

    query += """
        ORDER BY event_time DESC, alert_id DESC
        LIMIT %s
    """

    params.append(limit)

    return fetch_rows(query, tuple(params))


@router.get("/timeline")
def security_timeline():

    query = """
        WITH buckets AS (
            SELECT generate_series(
                date_trunc('minute', NOW()) - INTERVAL '59 minutes',
                date_trunc('minute', NOW()),
                INTERVAL '1 minute'
            ) AS bucket
        ),

        events AS (
            SELECT
                date_trunc('minute', event_time) AS bucket,

                COUNT(*) AS total,

                COUNT(*) FILTER (
                    WHERE correlation_status = 'DETECTED_AND_BLOCKED'
                ) AS blocked,

                COUNT(*) FILTER (
                    WHERE correlation_status = 'DETECTED_AND_ALLOWED'
                ) AS allowed,

                COUNT(*) FILTER (
                    WHERE correlation_status = 'UNMATCHED'
                ) AS unmatched,

                COUNT(*) FILTER (
                    WHERE correlation_status = 'AMBIGUOUS'
                ) AS ambiguous

            FROM ids_firewall_correlation

            WHERE event_time >=
                date_trunc('minute', NOW()) - INTERVAL '59 minutes'
              AND event_time <= NOW()

            GROUP BY 1
        )

        SELECT
            b.bucket AS timestamp,
            COALESCE(e.total, 0) AS total,
            COALESCE(e.blocked, 0) AS blocked,
            COALESCE(e.allowed, 0) AS allowed,
            COALESCE(e.unmatched, 0) AS unmatched,
            COALESCE(e.ambiguous, 0) AS ambiguous

        FROM buckets b

        LEFT JOIN events e
            ON b.bucket = e.bucket

        ORDER BY b.bucket
    """

    return fetch_rows(query)


@router.get("/signatures")
def security_signatures():

    query = """
        SELECT
            signature_id,
            signature,
            severity,
            COUNT(*) AS alert_count,
            MAX(event_time) AS last_seen

        FROM ids_alerts

        GROUP BY
            signature_id,
            signature,
            severity

        ORDER BY alert_count DESC
    """

    return fetch_rows(query)

@router.get("/incidents")
def security_incidents(
    limit: int = Query(default=30, ge=1, le=200)
):

    query = """
        SELECT
            incident_id,
            host(source_ip) AS source_ip,
            host(destination_ip) AS destination_ip,
            source_port,
            destination_port,
            protocol,
            signature_id,
            signature,
            first_seen,
            last_seen,
            alert_count,
            blocked_count,
            allowed_count,
            unmatched_count,
            ambiguous_count

        FROM security_incidents

        ORDER BY last_seen DESC

        LIMIT %s
    """

    return fetch_rows(query, (limit,))


@router.get("/incidents/{incident_id}")
def incident_details(incident_id: int):

    query = """
        SELECT
            incident_id,
            host(source_ip) AS source_ip,
            host(destination_ip) AS destination_ip,
            source_port,
            destination_port,
            protocol,
            signature,
            first_seen,
            last_seen,
            alert_count,
            blocked_count,
            allowed_count,
            unmatched_count,
            ambiguous_count,
            related_alerts

        FROM security_incidents

        WHERE incident_id = %s
    """

    incidents = fetch_rows(query, (incident_id,))

    if not incidents:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    evidence_query = """
        SELECT
            c.alert_id,
            c.event_time,
            c.firewall_event_id,
            c.firewall_action,
            c.correlation_status

        FROM ids_firewall_correlation c

        JOIN security_incidents i
            ON c.alert_id = ANY(i.related_alerts)

        WHERE i.incident_id = %s

        ORDER BY c.event_time DESC

        LIMIT 100
    """

    return {
        "incident": incidents[0],
        "evidence": fetch_rows(
            evidence_query,
            (incident_id,)
        )
    }


@router.get("/anomalies")
def security_anomalies(
    limit: int = Query(default=30, ge=1, le=200)
):

    query = """
        SELECT
            anomaly_id,
            detected_at,
            host(source_ip) AS source_ip,
            host(destination_ip) AS destination_ip,
            destination_port,
            protocol,
            rule_id,
            anomaly_type,
            attempts_in_window,
            related_alerts,
            blocked_alerts,
            unmatched_alerts,
            ambiguous_alerts,
            detection_window_seconds,
            detection_threshold,
            investigation_status

        FROM security_anomalies

        ORDER BY detected_at DESC

        LIMIT %s
    """

    return fetch_rows(query, (limit,))