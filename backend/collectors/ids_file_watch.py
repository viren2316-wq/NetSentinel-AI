import json
import os
import time

from pathlib import Path

from backend.database.connection import connect_database
from backend.collectors.ids_collector import store_alert


LOG_FILE = (
    Path(__file__).resolve().parents[2]
    / "reports"
    / "ids"
    / "eve.json"
)

POLL_INTERVAL = 1


def main():

    print("NetSentinel IDS file watcher started")
    print(f"Monitoring: {LOG_FILE}")

    log_file = None
    file_identity = None

    try:
        with connect_database() as conn:

            print("Database connected", flush=True)

            while True:

                try:
                    info = LOG_FILE.stat()

                except FileNotFoundError:
                    time.sleep(POLL_INTERVAL)
                    continue

                identity = (info.st_dev, info.st_ino)

                if (
                    log_file is None
                    or identity != file_identity
                ):

                    if log_file is not None:
                        log_file.close()

                    log_file = LOG_FILE.open("rb")

                    opened = os.fstat(log_file.fileno())

                    file_identity = (
                        opened.st_dev,
                        opened.st_ino
                    )

                    print(
                        "IDS log file opened",
                        flush=True
                    )

                elif info.st_size < log_file.tell():
                    log_file.seek(0)

                position = log_file.tell()
                line = log_file.readline()

                if not line or not line.endswith(b"\n"):

                    log_file.seek(position)
                    time.sleep(POLL_INTERVAL)
                    continue

                try:
                    event = json.loads(line)
                    store_alert(conn, event)

                except (
                    json.JSONDecodeError,
                    KeyError,
                    ValueError
                ) as error:

                    print(
                        f"Invalid IDS record: {error}",
                        flush=True
                    )

    except KeyboardInterrupt:
        print("\nIDS watcher stopped")

    finally:
        if log_file is not None:
            log_file.close()


if __name__ == "__main__":
    main()