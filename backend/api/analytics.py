from fastapi import APIRouter

from backend.api.main import fetch_rows


router = APIRouter(prefix="/api/firewall")


@router.get("/analytics")
def firewall_analytics():

    traffic = fetch_rows("""
        WITH bounds AS (
            SELECT date_bin(
                INTERVAL '5 seconds',
                NOW(),
                TIMESTAMPTZ '2000-01-01'
            ) AS last_bucket
        ),
        buckets AS (
            SELECT generate_series(
                last_bucket - INTERVAL '55 seconds',
                last_bucket,
                INTERVAL '5 seconds'
            ) AS bucket
            FROM bounds
        ),
        counts AS (
            SELECT
                date_bin(
                    INTERVAL '5 seconds',
                    received_at,
                    TIMESTAMPTZ '2000-01-01'
                ) AS bucket,

                COUNT(*) FILTER (
                    WHERE action = 'ALLOW'
                ) AS allowed,

                COUNT(*) FILTER (
                    WHERE action = 'BLOCK'
                ) AS blocked

            FROM firewall_events

            WHERE received_at >= (
                SELECT last_bucket - INTERVAL '55 seconds'
                FROM bounds
            )

            GROUP BY 1
        )
        SELECT
            buckets.bucket AS timestamp,
            COALESCE(counts.allowed, 0) AS allowed,
            COALESCE(counts.blocked, 0) AS blocked

        FROM buckets

        LEFT JOIN counts USING (bucket)

        ORDER BY buckets.bucket;
    """)

    protocols = fetch_rows("""
        SELECT
            protocol,
            COUNT(*) AS packets

        FROM firewall_events

        WHERE received_at >= NOW() - INTERVAL '5 minutes'

        GROUP BY protocol

        ORDER BY packets DESC;
    """)

    blocked_ports = fetch_rows("""
        SELECT
            destination_port AS port,
            COUNT(*) AS packets

        FROM firewall_events

        WHERE action = 'BLOCK'
        AND destination_port IS NOT NULL
        AND received_at >= NOW() - INTERVAL '5 minutes'

        GROUP BY destination_port

        ORDER BY packets DESC

        LIMIT 5;
    """)

    return {
        "traffic": traffic,
        "protocols": protocols,
        "blocked_ports": blocked_ports
    }