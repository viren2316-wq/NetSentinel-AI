import re
import socket

from psycopg import Error
from backend.database.connection import connect_database


BIND_ADDRESS = "10.77.30.1"
PORT = 5514
MAX_MESSAGE_SIZE = 8192

AUTHORIZED_DEVICES = {
    "10.77.30.2": "ns-router"
}


SEVERITIES = {
    0: "EMERGENCY",
    1: "ALERT",
    2: "CRITICAL",
    3: "ERROR",
    4: "WARNING",
    5: "NOTICE",
    6: "INFORMATIONAL",
    7: "DEBUG"
}


def categorize_message(message, facility):

    text = message.lower()

    if facility in (4, 10):
        return "AUTHENTICATION"

    if any(
        word in text
        for word in (
            "interface",
            "link down",
            "link up"
        )
    ):
        return "NETWORK"

    if any(
        word in text
        for word in (
            "firewall",
            "blocked",
            "denied"
        )
    ):
        return "SECURITY"

    if any(
        word in text
        for word in (
            "service",
            "started",
            "stopped",
            "failed"
        )
    ):
        return "SERVICE"

    if any(
        word in text
        for word in (
            "configuration",
            "configuration changed"
        )
    ):
        return "CONFIGURATION"

    return "SYSTEM"


def parse_syslog(raw_message, source_ip):

    text = raw_message.strip()

    facility = None
    severity = None
    reported_timestamp = None
    tag = None

    priority_match = re.match(
        r"^<(\d{1,3})>",
        text
    )

    if priority_match:

        priority = int(priority_match.group(1))

        if 0 <= priority <= 191:

            facility = priority // 8
            severity = priority % 8

            text = text[
                priority_match.end():
            ].strip()

    timestamp_match = re.match(
        r"^([A-Z][a-z]{2}\s+\d{1,2}\s+"
        r"\d{2}:\d{2}:\d{2})\s+",
        text
    )

    if timestamp_match:

        reported_timestamp = timestamp_match.group(1)

        text = text[
            timestamp_match.end():
        ].strip()

    tag_match = re.match(
        r"^(?:\S+\s+)?"
        r"([A-Za-z0-9_.@-]+(?:\[\d+\])?):\s*",
        text
    )

    if tag_match:

        tag = tag_match.group(1)

        text = text[
            tag_match.end():
        ].strip()

    return {
        "source_ip": source_ip,
        "device": AUTHORIZED_DEVICES[source_ip],
        "facility": facility,
        "severity": severity,
        "severity_name": SEVERITIES.get(
            severity,
            "UNKNOWN"
        ),
        "reported_timestamp": reported_timestamp,
        "tag": tag,
        "category": categorize_message(text, facility),
        "message": text,
        "raw_message": raw_message
    }


def store_event(event):

    query = """
        INSERT INTO syslog_events (
            source_ip,
            device,
            facility,
            severity,
            severity_name,
            reported_timestamp,
            tag,
            category,
            message,
            raw_message
        )

        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
    """

    values = (
        event["source_ip"],
        event["device"],
        event["facility"],
        event["severity"],
        event["severity_name"],
        event["reported_timestamp"],
        event["tag"],
        event["category"],
        event["message"],
        event["raw_message"]
    )

    with connect_database() as conn:

        with conn.cursor() as cursor:
            cursor.execute(query, values)

        conn.commit()


def main():

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    ) as server:

        server.bind((BIND_ADDRESS, PORT))

        print(
            f"Syslog collector listening on "
            f"{BIND_ADDRESS}:{PORT}/UDP",
            flush=True
        )

        try:

            while True:

                data, address = server.recvfrom(
                    MAX_MESSAGE_SIZE + 1
                )

                source_ip = address[0]

                if source_ip not in AUTHORIZED_DEVICES:
                    continue

                if len(data) > MAX_MESSAGE_SIZE:
                    continue

                raw = data.decode(
                    "utf-8",
                    errors="replace"
                ).replace("\x00", "\ufffd")

                event = parse_syslog(
                    raw,
                    source_ip
                )

                try:

                    store_event(event)

                    print(
                        f"[SYSLOG] "
                        f"[{event['severity_name']}] "
                        f"{event['device']} | "
                        f"{event['category']} | "
                        f"{event['message'][:200]!r}",
                        flush=True
                    )

                except Error as error:

                    print(
                        f"Database error: {error}",
                        flush=True
                    )

        except KeyboardInterrupt:

            print("\nSyslog collector stopped")


if __name__ == "__main__":
    main()