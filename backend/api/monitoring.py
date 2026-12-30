from fastapi import APIRouter

from backend.api.main import fetch_rows


router = APIRouter(prefix="/api/monitoring")


@router.get("/overview")
def monitoring_overview():
    devices = fetch_rows("""
        SELECT DISTINCT ON (device)
            id,
            device,
            host(management_ip) AS management_ip,
            sample_time,
            poll_success,
            uptime_ticks,
            poll_duration_ms,

            CASE
                WHEN sample_time < NOW() - INTERVAL '20 seconds'
                    THEN 'STALE'
                WHEN poll_success
                    THEN 'ONLINE'
                ELSE 'POLL_FAILED'
            END AS status

        FROM device_samples

        ORDER BY device, sample_time DESC, id DESC;
    """)

    for device in devices:
        device["interfaces"] = fetch_rows("""
            SELECT
                interface_index,
                interface_name,
                operational_status,
                in_bps,
                out_bps,
                in_errors,
                out_errors,
                speed_mbps

            FROM interface_samples

            WHERE sample_id = %s

            ORDER BY interface_index;
        """, (device["id"],))

        device["history"] = fetch_rows("""
            SELECT
                d.sample_time,
                i.interface_name,
                i.in_bps,
                i.out_bps

            FROM interface_samples i

            JOIN device_samples d
                ON d.id = i.sample_id

            WHERE d.device = %s
            AND d.sample_time >= NOW() - INTERVAL '60 seconds'

            ORDER BY d.sample_time ASC;
        """, (device["device"],))

    return {"devices": devices}