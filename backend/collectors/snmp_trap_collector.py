import re
import sys

from psycopg import Error
from backend.database.connection import connect_database


AUTHORIZED_DEVICES = {
    "10.77.30.2": "ns-router"
}


TRAP_TYPES = {

    ".1.3.6.1.6.3.1.1.5.1": (
        "coldStart",
        "NOTICE",
        "DEVICE_RESTART"
    ),

    ".1.3.6.1.6.3.1.1.5.2": (
        "warmStart",
        "NOTICE",
        "DEVICE_RESTART"
    ),

    ".1.3.6.1.6.3.1.1.5.3": (
        "linkDown",
        "WARNING",
        "INTERFACE"
    ),

    ".1.3.6.1.6.3.1.1.5.4": (
        "linkUp",
        "NOTICE",
        "INTERFACE"
    ),

    ".1.3.6.1.6.3.1.1.5.5": (
        "authenticationFailure",
        "WARNING",
        "AUTHENTICATION"
    )

}


def parse_trap(line):

    if not line.startswith("NETSENTINEL_TRAP|"):
        return None

    parts = line.strip().split("|", 2)

    if len(parts) != 3:
        return None

    transport = parts[1]
    varbinds = parts[2]

    source_match = re.search(
        r"UDP:\s*\[(\d+\.\d+\.\d+\.\d+)\]",
        transport
    )

    if not source_match:
        return None

    source_ip = source_match.group(1)

    if source_ip not in AUTHORIZED_DEVICES:
        return None

    oid_match = re.search(
        r"\.1\.3\.6\.1\.6\.3\.1\.1\.4\.1\.0"
        r"\s*=\s*OID:\s*(\.[0-9.]+)",
        varbinds
    )

    if not oid_match:
        return None

    trap_oid = oid_match.group(1)

    name, severity, category = TRAP_TYPES.get(
        trap_oid,
        (
            "Unknown notification",
            "INFORMATIONAL",
            "OTHER"
        )
    )

    return {
        "source_ip": source_ip,
        "device": AUTHORIZED_DEVICES[source_ip],
        "trap_oid": trap_oid,
        "trap_name": name,
        "severity": severity,
        "category": category,
        "test_marker": "LAB TEST:" in varbinds,
        "raw_varbinds": varbinds.replace(
            "\x00",
            "\ufffd"
        )
    }


def store_trap(event):

    query = """
        INSERT INTO snmp_trap_events (
            source_ip,
            device,
            trap_oid,
            trap_name,
            severity,
            category,
            test_marker,
            raw_varbinds
        )

        VALUES (
            %s, %s, %s, %s,
            %s, %s, %s, %s
        )
    """

    values = (
        event["source_ip"],
        event["device"],
        event["trap_oid"],
        event["trap_name"],
        event["severity"],
        event["category"],
        event["test_marker"],
        event["raw_varbinds"]
    )

    with connect_database() as conn:

        with conn.cursor() as cursor:

            cursor.execute(query, values)

        conn.commit()


def main():

    print(
        "NetSentinel SNMP trap collector started",
        flush=True
    )

    try:

        for line in sys.stdin:

            event = parse_trap(line)

            if not event:
                continue

            try:

                store_trap(event)

                print(
                    f"[SNMP TRAP] "
                    f"{event['device']} | "
                    f"{event['trap_name']} | "
                    f"{event['severity']} | "
                    f"{event['category']}",
                    flush=True
                )

            except Error as error:

                print(
                    f"Database error: {error}",
                    flush=True
                )

    except KeyboardInterrupt:

        print("\nSNMP trap collector stopped")


if __name__ == "__main__":
    main()