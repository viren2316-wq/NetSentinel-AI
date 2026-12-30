import argparse
import ipaddress
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


PACKET_PATTERN = re.compile(
    r"^(\d+(?:\.\d+)?)\s+IP\s+(\S+)\s+>\s+(\S+):\s+(.*)$"
)


def parse_endpoint(endpoint):
    try:
        return str(ipaddress.IPv4Address(endpoint)), None
    except ValueError:
        address, _, port = endpoint.rpartition(".")
        return str(ipaddress.IPv4Address(address)), int(port)


def parse_packet(line, action):
    match = PACKET_PATTERN.match(line.strip())

    if not match:
        return None

    timestamp, source, destination, details = match.groups()

    source_ip, source_port = parse_endpoint(source)
    destination_ip, destination_port = parse_endpoint(destination)

    if "ICMP" in details:
        protocol = "ICMP"
    elif "Flags [" in details or details.startswith("TCP"):
        protocol = "TCP"
    elif details.startswith("UDP"):
        protocol = "UDP"
    else:
        protocol = "OTHER"

    return {
        "timestamp": datetime.fromtimestamp(
            float(timestamp), timezone.utc
        ).isoformat(),
        "source_ip": source_ip,
        "destination_ip": destination_ip,
        "source_port": source_port,
        "destination_port": destination_port,
        "protocol": protocol,
        "action": action,
        "device": "ns-router"
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--action",
        required=True,
        choices=["ALLOW", "BLOCK"]
    )

    parser.add_argument(
        "--output",
        default="reports/firewall_events.jsonl"
    )

    args = parser.parse_args()

    output_file = Path(args.output)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("a", encoding="utf-8") as file:
        for line in sys.stdin:
            try:
                event = parse_packet(line, args.action)

                if event is None:
                    continue

                record = json.dumps(event)

                file.write(record + "\n")
                file.flush()

                print(record, flush=True)

            except ValueError as error:
                print(f"Parsing error: {error}", file=sys.stderr)


if __name__ == "__main__":
    main()