import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")


def connect_database():
    return psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
        autocommit=True
    )


def insert_firewall_event(connection, event):
    query = """
        INSERT INTO firewall_events (
            event_time,
            source_ip,
            destination_ip,
            source_port,
            destination_port,
            protocol,
            action,
            device
        )
        VALUES (
            %s::timestamptz,
            %s::inet,
            %s::inet,
            %s, %s, %s, %s, %s
        )
        RETURNING id;
    """

    values = (
        event["timestamp"],
        event["source_ip"],
        event["destination_ip"],
        event["source_port"],
        event["destination_port"],
        event["protocol"],
        event["action"],
        event["device"]
    )

    with connection.cursor() as cursor:
        cursor.execute(query, values)
        return cursor.fetchone()[0]


if __name__ == "__main__":
    with connect_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            print("Connected to:", cursor.fetchone()[0])

            cursor.execute(
                "SELECT COUNT(*) FROM firewall_events;"
            )

            print("Stored firewall events:", cursor.fetchone()[0])