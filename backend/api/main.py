import asyncio
from typing import Literal

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect
)
from fastapi.encoders import jsonable_encoder
from psycopg.rows import dict_row

from backend.database.connection import connect_database


app = FastAPI(
    title="NetSentinel AI",
    description="Network monitoring and security analytics API",
    version="1.0.0"
)


EVENT_FIELDS = """
    id,
    event_time,
    host(source_ip) AS source_ip,
    host(destination_ip) AS destination_ip,
    source_port,
    destination_port,
    protocol,
    action,
    device
"""


def fetch_rows(query, params=()):
    with connect_database() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


@app.get("/api/health")
def health_check():
    try:
        fetch_rows("SELECT 1 AS status")

        return {
            "status": "online",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )


@app.get("/api/firewall/events")
def firewall_events(
    limit: int = Query(default=50, ge=1, le=200),
    action: Literal["ALLOW", "BLOCK"] | None = None
):
    if action:
        query = f"""
            SELECT {EVENT_FIELDS}
            FROM firewall_events
            WHERE action = %s
            ORDER BY id DESC
            LIMIT %s
        """

        return fetch_rows(query, (action, limit))

    query = f"""
        SELECT {EVENT_FIELDS}
        FROM firewall_events
        ORDER BY id DESC
        LIMIT %s
    """

    return fetch_rows(query, (limit,))


@app.get("/api/firewall/stats")
def firewall_stats():
    query = """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (
                WHERE action = 'ALLOW'
            ) AS allowed,
            COUNT(*) FILTER (
                WHERE action = 'BLOCK'
            ) AS blocked,
            COUNT(DISTINCT source_ip) AS unique_sources,
            COUNT(*) FILTER (
                WHERE received_at >= NOW() - INTERVAL '60 seconds'
            ) AS packets_last_minute
        FROM firewall_events
    """

    return fetch_rows(query)[0]


def get_new_events(after_id):
    query = f"""
        SELECT {EVENT_FIELDS}
        FROM firewall_events
        WHERE id > %s
        ORDER BY id ASC
        LIMIT 200
    """

    return fetch_rows(query, (after_id,))


@app.websocket("/ws/firewall")
async def firewall_stream(
    websocket: WebSocket,
    after_id: int = 0
):
    origin = websocket.headers.get("origin")

    allowed_origins = {
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    }

    if origin and origin not in allowed_origins:
        await websocket.close(code=1008)
        return

    await websocket.accept()

    cursor = max(0, after_id)

    try:
        while True:
            events = await asyncio.to_thread(
                get_new_events,
                cursor
            )

            if events:
                cursor = events[-1]["id"]

            await websocket.send_json({
                "type": "firewall_events",
                "events": jsonable_encoder(events),
                "last_id": cursor
            })

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass

    except Exception:
        await websocket.close(code=1011)