import argparse
import subprocess
import time

from backend.database.connection import connect_database

from backend.collectors.config_drift import (
    BASELINE_PATH,
    compare_configurations
)


POLL_INTERVAL = 15

CAPTURE_COMMAND = [
    "sudo", "-n", "docker", "exec",
    "ns-router",
    "sh", "-ec",
    """
    printf "IP_FORWARD="
    cat /proc/sys/net/ipv4/ip_forward
    iptables-save -t filter
    """
]


def collect_configuration():
    try:
        result = subprocess.run(
            CAPTURE_COMMAND,
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        comparison = compare_configurations(
            BASELINE_PATH.read_text(),
            result.stdout
        )

        comparison["error_message"] = None

        return comparison

    except (
        subprocess.SubprocessError,
        OSError,
        ValueError
    ) as error:

        return {
            "device": "ns-router",
            "status": "COLLECTION_ERROR",
            "baseline_hash": None,
            "current_hash": None,
            "differences": [],
            "error_message": (
                f"Configuration capture failed: "
                f"{type(error).__name__}. "
                "Check router availability and Docker access."
            )
        }


def store_sample(sample, test_marker=False):
    query = """
        INSERT INTO configuration_samples (
            device,
            status,
            baseline_hash,
            current_hash,
            differences,
            error_message,
            test_marker
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    with connect_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (
                    sample["device"],
                    sample["status"],
                    sample["baseline_hash"],
                    sample["current_hash"],
                    "\n".join(sample["differences"]),
                    sample["error_message"],
                    test_marker
                )
            )

            cursor.fetchone()


def monitor(once=False, test_marker=False):

    print("NetSentinel configuration monitor started")
    print(f"Polling interval: {POLL_INTERVAL} seconds")

    while True:
        sample = collect_configuration()

        try:
            store_sample(sample, test_marker)

            print(
                f"[{sample['status']}] "
                f"{sample['device']} | "
                f"Test: {test_marker}",
                flush=True
            )

            if sample["error_message"]:
                print(sample["error_message"], flush=True)

            if sample["differences"]:
                print(
                    "\n".join(sample["differences"]),
                    flush=True
                )

        except Exception as error:
            print(
                f"[DATABASE ERROR] {type(error).__name__}",
                flush=True
            )

            if once:
                return 1

        if once:
            return (
                1 if sample["status"] == "COLLECTION_ERROR"
                else 0
            )

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--once",
        action="store_true"
    )

    parser.add_argument(
        "--test",
        action="store_true"
    )

    args = parser.parse_args()

    if args.test and not args.once:
        parser.error("--test requires --once")

    try:
        raise SystemExit(
            monitor(
                once=args.once,
                test_marker=args.test
            )
        )

    except KeyboardInterrupt:
        print("\nConfiguration monitor stopped")