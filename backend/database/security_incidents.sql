CREATE OR REPLACE VIEW security_incidents AS

WITH ordered_alerts AS (

    SELECT
        *,

        LAG(event_time) OVER (
            PARTITION BY
                source_ip,
                destination_ip,
                source_port,
                destination_port,
                protocol,
                signature_id
            ORDER BY event_time, alert_id
        ) AS previous_event

    FROM ids_firewall_correlation

),

marked_alerts AS (

    SELECT
        *,

        CASE
            WHEN previous_event IS NULL THEN 1

            WHEN event_time - previous_event >
                INTERVAL '15 seconds'
            THEN 1

            ELSE 0
        END AS new_incident

    FROM ordered_alerts

),

grouped_alerts AS (

    SELECT
        *,

        SUM(new_incident) OVER (
            PARTITION BY
                source_ip,
                destination_ip,
                source_port,
                destination_port,
                protocol,
                signature_id
            ORDER BY event_time, alert_id
            ROWS UNBOUNDED PRECEDING
        ) AS incident_group

    FROM marked_alerts

)

SELECT
    MIN(alert_id) AS incident_id,

    source_ip,
    destination_ip,
    source_port,
    destination_port,
    protocol,
    signature_id,

    MAX(signature) AS signature,

    MIN(event_time) AS first_seen,
    MAX(event_time) AS last_seen,

    COUNT(*) AS alert_count,

    COUNT(*) FILTER (
        WHERE correlation_status = 'DETECTED_AND_BLOCKED'
    ) AS blocked_count,

    COUNT(*) FILTER (
        WHERE correlation_status = 'DETECTED_AND_ALLOWED'
    ) AS allowed_count,

    COUNT(*) FILTER (
        WHERE correlation_status = 'UNMATCHED'
    ) AS unmatched_count,

    COUNT(*) FILTER (
        WHERE correlation_status = 'AMBIGUOUS'
    ) AS ambiguous_count,

    ARRAY_AGG(
        alert_id ORDER BY event_time, alert_id
    ) AS related_alerts

FROM grouped_alerts

GROUP BY
    source_ip,
    destination_ip,
    source_port,
    destination_port,
    protocol,
    signature_id,
    incident_group;