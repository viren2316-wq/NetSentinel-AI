from fastapi import APIRouter

from backend.api.main import fetch_rows


router = APIRouter(prefix="/api/monitoring")


@router.get("/reachability")
def network_reachability():
    devices = fetch_rows("""
        WITH latest AS (
            SELECT DISTINCT ON (device)
                device,
                host(target_ip) AS target_ip,
                sample_time,
                status,
                packet_loss,
                avg_latency_ms

            FROM icmp_samples

            WHERE probe_source = 'wsl-host'

            ORDER BY device, sample_time DESC, id DESC
        ),
        performance AS (
            SELECT
                device,

                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE status = 'REACHABLE'
                    )
                    / NULLIF(
                        COUNT(*) FILTER (
                            WHERE status IN (
                                'REACHABLE', 'UNREACHABLE'
                            )
                        ),
                        0
                    ),
                    1
                ) AS reachability_percent

            FROM icmp_samples

            WHERE sample_time >= NOW() - INTERVAL '5 minutes'
            AND probe_source = 'wsl-host'

            GROUP BY device
        )

        SELECT
            latest.device,
            latest.target_ip,
            latest.sample_time,
            latest.packet_loss,
            latest.avg_latency_ms,
            performance.reachability_percent,

            CASE
                WHEN latest.sample_time <
                    NOW() - INTERVAL '30 seconds'
                    THEN 'STALE'
                ELSE latest.status
            END AS status

        FROM latest

        LEFT JOIN performance USING (device)

        ORDER BY latest.device;
    """)

    return {"devices": devices}