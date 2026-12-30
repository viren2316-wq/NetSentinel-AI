import time

from pathlib import Path
from psycopg import Error

from backend.database.connection import connect_database


SQL_FILE = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "notify_anomalies.sql"
)

POLL_INTERVAL = 5


def main():

    query = SQL_FILE.read_text()

    print(
        "NetSentinel proactive alert collector started",
        flush=True
    )

    try:

        while True:

            try:

                with connect_database() as conn:

                    with conn.cursor() as cursor:

                        cursor.execute(query)

                        notifications = cursor.fetchall()

                    conn.commit()

                    for notification in notifications:

                        print(
                            "[PROACTIVE ALERT]",
                            notification,
                            flush=True
                        )

            except Error as error:

                print(
                    f"Alert collector database error: {error}",
                    flush=True
                )

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:

        print("\nAlert collector stopped")


if __name__ == "__main__":
    main()