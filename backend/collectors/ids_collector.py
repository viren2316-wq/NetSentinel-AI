import sys
import json
import hashlib

from datetime import datetime
from psycopg.types.json import Jsonb
from backend.database.connection import connect_database


def store_alert(conn, event):

    if event.get("event_type") != "alert":
        return

    alert = event["alert"]

    canonical_event = json.dumps(
        event,
        sort_keys=True,
        separators=(",", ":")
    )

    event_hash = hashlib.sha256(
        canonical_event.encode()
    ).hexdigest()

    event_time = datetime.fromisoformat(
        event["timestamp"]
    )

    query = """
        INSERT INTO ids_alerts (
            event_time,
            source_ip,
            destination_ip,
            source_port,
            destination_port,
            protocol,
            signature_id,
            signature,
            category,
            severity,
            ids_action,
            interface_name,
            flow_id,
            event_hash,
            raw_event
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        ON CONFLICT (event_hash) DO NOTHING
        RETURNING id
    """

    values = (
        event_time,
        event["src_ip"],
        event["dest_ip"],
        event.get("src_port"),
        event.get("dest_port"),
        event.get("proto"),
        alert["signature_id"],
        alert["signature"],
        alert.get("category"),
        alert.get("severity"),
        alert.get("action"),
        event.get("in_iface"),
        event.get("flow_id"),
        event_hash,
        Jsonb(event)
    )

    with conn.cursor() as cursor:
        cursor.execute(query, values)
        result = cursor.fetchone()

    conn.commit()

    if result:
        print(
            f"[IDS ALERT] "
            f"{event['src_ip']} -> "
            f"{event['dest_ip']} "
            f"Port: {event.get('dest_port')} | "
            f"{alert['signature']}",
            flush=True
        )


def main():

    print("Connecting to PostgreSQL...", flush=True)

    with connect_database() as conn:

        print("Database connected", flush=True)
        print("Live IDS collector started", flush=True)

        for line in sys.stdin:

            try:
                event = json.loads(line)
                store_alert(conn, event)

            except (json.JSONDecodeError, KeyError, ValueError) as error:
                print(
                    f"Invalid IDS event: {error}",
                    file=sys.stderr,
                    flush=True
                )


if __name__ == "__main__":
    main()