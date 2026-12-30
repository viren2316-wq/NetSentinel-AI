CREATE OR REPLACE VIEW security_anomalies AS

WITH activity AS (

    SELECT
        incident_id,
        source_ip,
        destination_ip,
        destination_port,
        protocol,
        signature_id,
        signature,
        first_seen,
        last_seen,

        COUNT(*) OVER attempt_window
            AS attempts_in_window,

        SUM(alert_count) OVER attempt_window
            AS related_alerts,

        SUM(blocked_count) OVER attempt_window
            AS blocked_alerts,

        SUM(unmatched_count) OVER attempt_window
            AS unmatched_alerts,

        SUM(ambiguous_count) OVER attempt_window
            AS ambiguous_alerts,

        MIN(last_seen) OVER attempt_window
            AS earliest_attempt

    FROM security_incidents

    WHERE signature_id = 1000001

    WINDOW attempt_window AS (

        PARTITION BY
            source_ip,
            destination_ip,
            destination_port,
            protocol,
            signature_id

        ORDER BY last_seen

        RANGE BETWEEN
            INTERVAL '60 seconds' PRECEDING
            AND CURRENT ROW

    )

)

SELECT
    incident_id AS anomaly_id,

    last_seen AS detected_at,

    source_ip,
    destination_ip,
    destination_port,
    protocol,

    'NS_REPEATED_RESTRICTED_CONNECTION'
        AS rule_id,

    'Repeated restricted service connection attempts'
        AS anomaly_type,

    attempts_in_window,
    related_alerts,
    blocked_alerts,
    unmatched_alerts,
    ambiguous_alerts,

    earliest_attempt,

    60 AS detection_window_seconds,
    3 AS detection_threshold,

    'REVIEW' AS investigation_status

FROM activity

WHERE attempts_in_window >= 3;