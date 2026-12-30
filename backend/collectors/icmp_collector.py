import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

from backend.database.connection import connect_database


TARGETS = {
    "ns-router": "10.77.30.2",
    "ns-client": "10.77.10.10",
    "ns-webserver": "10.77.20.10"
}

INTERVAL = 10


def probe(device, address):
    result = {
        "device": device,
        "target_ip": address,
        "status": "PROBE_ERROR",
        "sent": None,
        "received": None,
        "loss": None,
        "minimum": None,
        "average": None,
        "maximum": None
    }

    try:
        process = subprocess.run(
            [
                "ping",
                "-n",
                "-c", "3",
                "-W", "1",
                address
            ],
            env={**os.environ, "LC_ALL": "C"},
            capture_output=True,
            text=True,
            timeout=8
        )

    except (OSError, subprocess.TimeoutExpired):
        return result

    if process.returncode not in (0, 1):
        return result

    output = process.stdout

    packets = re.search(
        r"(\d+) packets transmitted,\s+(\d+)\s+(?:packets )?received",
        output
    )

    latency = re.search(
        r"=\s*([\d.]+)/([\d.]+)/([\d.]+)"
        r"(?:/[\d.]+)?\s*ms",
        output
    )

    if not packets:
        return result

    sent = int(packets.group(1))
    received = int(packets.group(2))

    if sent == 0:
        return result

    loss = (sent - received) / sent * 100

    result.update({
        "sent": sent,
        "received": received,
        "loss": loss,
        "status": (
            "REACHABLE" if received > 0 else "UNREACHABLE"
        )
    })

    if latency:
        result["minimum"] = float(latency.group(1))
        result["average"] = float(latency.group(2))
        result["maximum"] = float(latency.group(3))

    return result


def store_result(connection, result):
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO icmp_samples (
                probe_source,
                device,
                target_ip,
                status,
                packets_sent,
                packets_received,
                packet_loss,
                min_latency_ms,
                avg_latency_ms,
                max_latency_ms
            )
            VALUES (
                %s, %s, %s::inet, %s, %s,
                %s, %s, %s, %s, %s
            );
        """, (
            "wsl-host",
            result["device"],
            result["target_ip"],
            result["status"],
            result["sent"],
            result["received"],
            result["loss"],
            result["minimum"],
            result["average"],
            result["maximum"]
        ))


def main():
    print("NetSentinel ICMP collector started")
    print(f"Monitoring {len(TARGETS)} devices")

    with connect_database() as connection:
        with ThreadPoolExecutor(
            max_workers=len(TARGETS)
        ) as executor:

            while True:
                started = time.monotonic()

                futures = [
                    executor.submit(probe, name, address)
                    for name, address in TARGETS.items()
                ]

                results = [
                    future.result() for future in futures
                ]

                with connection.transaction():
                    for result in results:
                        store_result(connection, result)

                        print(
                            f"[{result['status']}] "
                            f"{result['device']} | "
                            f"Latency: {result['average']} ms | "
                            f"Loss: {result['loss']}%",
                            flush=True
                        )

                time.sleep(
                    max(
                        0,
                        INTERVAL - (
                            time.monotonic() - started
                        )
                    )
                )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nICMP collector stopped")