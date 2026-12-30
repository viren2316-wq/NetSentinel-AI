WITH ordered AS (

    SELECT
        *,

        LAG(detected_at) OVER (
            PARTITION BY
                rule_id,
                source_ip,
                destination_ip,
                destination_port,
                protocol
            ORDER BY detected_at, anomaly_id
        ) AS previous_detection

    FROM security_anomalies

),

marked AS (

    SELECT
        *,

        CASE
            WHEN previous_detection IS NULL THEN 1

            WHEN detected_at - previous_detection >
                INTERVAL '60 seconds'
            THEN 1

            ELSE 0
        END AS new_episode

    FROM ordered

),

episodes AS (

    SELECT
        *,

        SUM(new_episode) OVER (
            PARTITION BY
                rule_id,
                source_ip,
                destination_ip,
                destination_port,
                protocol
            ORDER BY detected_at, anomaly_id
            ROWS UNBOUNDED PRECEDING
        ) AS episode_group

    FROM marked

),

ranked AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY
                rule_id,
                source_ip,
                destination_ip,
                destination_port,
                protocol,
                episode_group
            ORDER BY detected_at, anomaly_id
        ) AS episode_position

    FROM episodes

)

INSERT INTO security_notifications (

    event_key,
    category,
    priority,
    title,
    message,
    observed_at,
    details

)

SELECT

    'ANOMALY:' || anomaly_id::text,

    'SECURITY_ANOMALY',

    'REVIEW',

    anomaly_type,

    host(source_ip) ||
    ' generated ' ||
    attempts_in_window::text ||
    ' restricted connection attempts targeting ' ||
    host(destination_ip) ||
    ':' ||
    destination_port::text,

    detected_at,

    jsonb_build_object(
        'anomaly_id', anomaly_id,
        'source_ip', host(source_ip),
        'destination_ip', host(destination_ip),
        'destination_port', destination_port,
        'attempts', attempts_in_window,
        'related_alerts', related_alerts,
        'blocked_alerts', blocked_alerts
    )

FROM ranked

WHERE episode_position = 1

AND detected_at BETWEEN
    NOW() - INTERVAL '2 minutes'
    AND NOW()

ON CONFLICT (event_key) DO NOTHING

RETURNING id, title, message;