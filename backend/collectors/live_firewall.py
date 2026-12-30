import json
import sys
from pathlib import Path

from backend.collectors.firewall_collector import parse_packet
from backend.database.connection import (
    connect_database,
    insert_firewall_event
)


def main():
    output = Path("reports/firewall_events.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)

    print("Connecting to PostgreSQL...", flush=True)

    with connect_database() as connection:
        print("Database connected", flush=True)
        print("Live firewall collector started", flush=True)

        with output.open("a", encoding="utf-8") as file:
            for line in sys.stdin:
                action, _, packet = line.strip().partition(" ")

                if action not in ("ALLOW", "BLOCK"):
                    continue

                try:
                    event = parse_packet(packet, action)

                except ValueError as error:
                    print(f"Parsing error: {error}", file=sys.stderr)
                    continue

                if event is None:
                    continue

                record = json.dumps(event)

                file.write(record + "\n")
                file.flush()

                event_id = insert_firewall_event(
                    connection,
                    event
                )

                print(
                    f"[{event['action']}] "
                    f"{event['source_ip']} -> "
                    f"{event['destination_ip']} "
                    f"Port: {event['destination_port']} "
                    f"| Database ID: {event_id}",
                    flush=True
                )


if __name__ == "__main__":
    main()