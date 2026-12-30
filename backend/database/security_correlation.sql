CREATE INDEX IF NOT EXISTS idx_firewall_correlation
ON firewall_events (
    source_ip,
    destination_ip,
    source_port,
    destination_port,
    protocol,
    event_time
);

CREATE OR REPLACE VIEW ids_firewall_correlation AS

SELECT
    i.id AS alert_id,
    i.event_time,
    i.source_ip,
    i.destination_ip,
    i.source_port,
    i.destination_port,
    i.protocol,
    i.signature_id,
    i.signature,
    i.severity,

    f.id AS firewall_event_id,
    f.action AS firewall_action,
    f.event_time AS firewall_event_time,
    f.candidate_count,

    CASE
        WHEN f.id IS NULL
            THEN 'UNMATCHED'

        WHEN f.candidate_count > 1
            THEN 'AMBIGUOUS'

        WHEN f.action = 'BLOCK'
            THEN 'DETECTED_AND_BLOCKED'

        WHEN f.action = 'ALLOW'
            THEN 'DETECTED_AND_ALLOWED'

        ELSE 'UNKNOWN'
    END AS correlation_status

FROM ids_alerts i

LEFT JOIN LATERAL (

    SELECT
        fw.id,
        fw.action,
        fw.event_time,
        COUNT(*) OVER () AS candidate_count

    FROM firewall_events fw

    WHERE fw.source_ip = i.source_ip
      AND fw.destination_ip = i.destination_ip
      AND fw.source_port IS NOT DISTINCT FROM i.source_port
      AND fw.destination_port IS NOT DISTINCT FROM i.destination_port
      AND fw.protocol = i.protocol
      AND fw.device = 'ns-router'

      AND fw.event_time BETWEEN
          i.event_time - INTERVAL '500 milliseconds'
          AND
          i.event_time + INTERVAL '500 milliseconds'

    ORDER BY
        ABS(EXTRACT(EPOCH FROM (
            fw.event_time - i.event_time
        ))),
        fw.id

    LIMIT 1

) f ON TRUE;