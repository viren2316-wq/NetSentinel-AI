import os
import re
import subprocess
import time
from pathlib import Path

from backend.database.connection import connect_database


PROJECT_ROOT = Path(__file__).resolve().parents[2]

TARGET = "10.77.30.2"
DEVICE = "ns-router"
INTERVAL = 5

SNMP_ENV = os.environ.copy()

SNMP_ENV["SNMPCONFPATH"] = str(
    PROJECT_ROOT / "config/snmp-v3-client.local"
)

SNMP_OPTIONS = [
    "-v3",
    "-l", "authPriv",
    "-u", "netsentinel_monitor",
    "-a", "SHA-256",
    "-x", "AES",
    "-m", "",
    "-On",
    "-t", "2",
    "-r", "1"
]

OIDS = {
    "name": ".1.3.6.1.2.1.2.2.1.2",
    "status": ".1.3.6.1.2.1.2.2.1.8",
    "in_octets": ".1.3.6.1.2.1.31.1.1.1.6",
    "out_octets": ".1.3.6.1.2.1.31.1.1.1.10",
    "in_errors": ".1.3.6.1.2.1.2.2.1.14",
    "out_errors": ".1.3.6.1.2.1.2.2.1.20",
    "speed": ".1.3.6.1.2.1.31.1.1.1.15"
}


def snmp_command(command, oid):
    result = subprocess.run(
        [command, *SNMP_OPTIONS, TARGET, oid],
        env=SNMP_ENV,
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        raise RuntimeError(f"SNMP query failed for {oid}")

    return result.stdout


def walk_column(oid, numeric=True):
    output = snmp_command("snmpwalk", oid)

    values = {}

    for line in output.splitlines():
        if " = " not in line:
            continue

        key, value = line.split(" = ", 1)

        if not key.startswith(oid + "."):
            continue

        index = int(key.rsplit(".", 1)[-1])

        if ": " not in value:
            continue

        value = value.split(": ", 1)[1].strip()

        if numeric:
            try:
                values[index] = int(value)
            except ValueError:
                continue
        else:
            values[index] = value.strip('"')

    return values


def get_uptime():
    output = snmp_command(
        "snmpget",
        ".1.3.6.1.2.1.1.3.0"
    )

    match = re.search(r"\((\d+)\)", output)

    if not match:
        raise RuntimeError("Invalid uptime response")

    return int(match.group(1))


def get_interfaces():
    columns = {}

    for name, oid in OIDS.items():
        columns[name] = walk_column(
            oid,
            numeric=(name != "name")
        )

    if not columns["name"] or not columns["status"]:
        raise RuntimeError("Interface discovery failed")

    interfaces = []

    for index, name in columns["name"].items():
        if index not in columns["status"]:
            continue

        interfaces.append({
            "index": index,
            "name": name,
            "status": columns["status"][index],
            "in_octets": columns["in_octets"].get(index),
            "out_octets": columns["out_octets"].get(index),
            "in_errors": columns["in_errors"].get(index),
            "out_errors": columns["out_errors"].get(index),
            "speed": columns["speed"].get(index)
        })

    return interfaces


def calculate_rate(current, previous, elapsed):
    if current is None or previous is None:
        return None

    if elapsed <= 0 or current < previous:
        return None

    return (current - previous) * 8 / elapsed


def main():
    previous = {}
    previous_time = None
    previous_uptime = None

    print("NetSentinel SNMPv3 collector started")
    print(f"Polling {TARGET} every {INTERVAL} seconds")

    with connect_database() as connection:
        while True:
            started = time.monotonic()

            try:
                uptime = get_uptime()
                interfaces = get_interfaces()
                success = True
                error = None

            except (
                RuntimeError,
                ValueError,
                subprocess.TimeoutExpired
            ) as exc:
                uptime = None
                interfaces = []
                success = False
                error = str(exc)

            now = time.monotonic()
            duration = (now - started) * 1000

            elapsed = (
                now - previous_time
                if previous_time is not None
                else 0
            )

            if (
                not success
                or previous_uptime is None
                or uptime < previous_uptime
            ):
                previous = {}

            with connection.transaction():
                with connection.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO device_samples (
                            device,
                            management_ip,
                            poll_success,
                            uptime_ticks,
                            poll_duration_ms,
                            error
                        )
                        VALUES (%s, %s::inet, %s, %s, %s, %s)
                        RETURNING id;
                    """, (
                        DEVICE,
                        TARGET,
                        success,
                        uptime,
                        duration,
                        error
                    ))

                    sample_id = cursor.fetchone()[0]

                    for interface in interfaces:
                        key = interface["index"]
                        old = previous.get(key, {})

                        if old.get("name") != interface["name"]:
                            old = {}

                        in_bps = calculate_rate(
                            interface["in_octets"],
                            old.get("in_octets"),
                            elapsed
                        )

                        out_bps = calculate_rate(
                            interface["out_octets"],
                            old.get("out_octets"),
                            elapsed
                        )

                        cursor.execute("""
                            INSERT INTO interface_samples (
                                sample_id,
                                interface_index,
                                interface_name,
                                operational_status,
                                in_octets,
                                out_octets,
                                in_errors,
                                out_errors,
                                in_bps,
                                out_bps,
                                speed_mbps
                            )
                            VALUES (
                                %s, %s, %s, %s, %s, %s,
                                %s, %s, %s, %s, %s
                            );
                        """, (
                            sample_id,
                            key,
                            interface["name"],
                            interface["status"],
                            interface["in_octets"],
                            interface["out_octets"],
                            interface["in_errors"],
                            interface["out_errors"],
                            in_bps,
                            out_bps,
                            interface["speed"]
                        ))

            if success:
                print(
                    f"[ONLINE] {DEVICE} | "
                    f"Interfaces: {len(interfaces)} | "
                    f"Poll: {duration:.2f} ms",
                    flush=True
                )
            else:
                print(
                    f"[POLL FAILED] {DEVICE} | {error}",
                    flush=True
                )

            previous = {
                item["index"]: item
                for item in interfaces
            }

            previous_time = now
            previous_uptime = uptime

            time.sleep(
                max(0, INTERVAL - (time.monotonic() - started))
            )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSNMP collector stopped")