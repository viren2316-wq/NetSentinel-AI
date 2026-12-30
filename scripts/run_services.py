import os
import signal
import subprocess
import sys
import time

from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
PYTHON = str(ROOT / ".venv/bin/python")
LOG_DIR = ROOT / "reports/runtime"

os.chdir(ROOT)
os.umask(0o077)

LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.chmod(0o700)

processes = []


def start(name, command, stdin=None, pipe=False):

    log = (LOG_DIR / f"{name}.log").open("a")

    try:
        process = subprocess.Popen(
            command,
            stdin=stdin if stdin is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE if pipe else log,
            stderr=log,
            process_group=0
        )
    finally:
        log.close()

    processes.append((name, process))

    print(f"[STARTED] {name} | PID {process.pid}", flush=True)

    return process


def collector(module):
    return [
        PYTHON, "-u", "-m",
        f"backend.collectors.{module}"
    ]


def ollama_available():
    try:
        with urlopen(
            "http://127.0.0.1:11434/api/tags",
            timeout=2
        ) as response:
            return response.status == 200

    except OSError:
        return False


def shutdown():

    print("\nStopping managed services...")

    for name, process in reversed(processes):

        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    for name, process in reversed(processes):

        try:
            process.wait(timeout=5)

        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            process.wait()

        print(f"[STOPPED] {name}")


def main():

    try:

        if not ollama_available():
            start("ollama", ["ollama", "serve"])
        else:
            print("[AVAILABLE] Existing Ollama server")

        firewall_source = start(
            "firewall-source",
            [
                "sudo", "-n", "docker", "logs",
                "--tail", "0", "--follow", "ns-router"
            ],
            pipe=True
        )

        start(
            "firewall-collector",
            collector("live_firewall"),
            stdin=firewall_source.stdout
        )
        firewall_source.stdout.close()

        for module in (
            "ids_file_watch",
            "snmp_collector",
            "icmp_collector",
            "alert_collector",
            "syslog_collector",
            "config_drift_monitor"
        ):
            start(module, collector(module))

        os.environ["SNMP_PERSISTENT_DIR"] = str(
            ROOT / "config/snmp-traps.local/state"
        )

        trap_receiver = start(
            "snmptrapd",
            [
                "stdbuf", "-oL",
                "snmptrapd", "-f", "-Lo", "-C",
                "-c", str(
                    ROOT / "config/snmp-traps.local/receiver/snmptrapd.conf"
                ),
                "-m", "", "-On",
                "-F", r"NETSENTINEL_TRAP|%b|%v\n",
                "udp:10.77.30.1:9162"
            ],
            pipe=True
        )

        start(
            "snmp-trap-collector",
            collector("snmp_trap_collector"),
            stdin=trap_receiver.stdout
        )
        trap_receiver.stdout.close()

        start(
            "fastapi",
            [
                PYTHON, "-m", "uvicorn",
                "backend.api.dashboard:app",
                "--host", "127.0.0.1",
                "--port", "8000"
            ]
        )

        print("\nNetSentinel-AI services launched.")
        print("Dashboard: http://127.0.0.1:8000")
        print(f"Logs: {LOG_DIR}")
        print("Press Ctrl+C to stop managed services.")

        while True:

            for name, process in processes:

                if process.poll() is not None:
                    raise RuntimeError(
                        f"{name} exited. "
                        f"Review {LOG_DIR / (name + '.log')}"
                    )

            time.sleep(2)

    except KeyboardInterrupt:
        return 0

    except Exception as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        return 1

    finally:
        shutdown()


if __name__ == "__main__":
    sys.exit(main())