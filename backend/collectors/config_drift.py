import difflib
import hashlib
import re
import sys

from pathlib import Path


BASELINE_PATH = (
    Path(__file__).resolve().parents[2]
    / "config"
    / "firewall-baseline.rules"
)


def normalize_snapshot(raw):
    lines = []

    for line in raw.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        # Remove changing packet and byte counters.
        if line.startswith(":"):
            line = re.sub(
                r"\[\d+:\d+\]$",
                "[0:0]",
                line
            )

        lines.append(line)

    if not lines or lines[0] not in (
        "IP_FORWARD=0",
        "IP_FORWARD=1"
    ):
        raise ValueError("Missing or invalid IP forwarding state.")

    if len(lines) < 3 or lines[1] != "*filter":
        raise ValueError("Missing firewall filter table.")

    if lines[-1] != "COMMIT":
        raise ValueError("Incomplete firewall configuration.")

    for chain in ("INPUT", "FORWARD", "OUTPUT"):
        if not any(
            line.startswith(f":{chain} ")
            for line in lines
        ):
            raise ValueError(f"Missing required chain: {chain}")

    return "\n".join(lines) + "\n"


def fingerprint(snapshot):
    return hashlib.sha256(
        snapshot.encode("utf-8")
    ).hexdigest()


def compare_configurations(baseline_raw, current_raw):
    baseline = normalize_snapshot(baseline_raw)
    current = normalize_snapshot(current_raw)

    baseline_hash = fingerprint(baseline)
    current_hash = fingerprint(current)

    differences = list(
        difflib.unified_diff(
            baseline.splitlines(),
            current.splitlines(),
            fromfile="approved_baseline",
            tofile="current_configuration",
            lineterm=""
        )
    )

    return {
        "device": "ns-router",
        "status": (
            "COMPLIANT"
            if baseline_hash == current_hash
            else "DRIFT_DETECTED"
        ),
        "baseline_hash": baseline_hash,
        "current_hash": current_hash,
        "differences": differences
    }


def main():
    try:
        baseline = BASELINE_PATH.read_text()
        current = sys.stdin.read()

        result = compare_configurations(
            baseline,
            current
        )

        print(f"Device: {result['device']}")
        print(f"Status: {result['status']}")
        print(f"Baseline SHA-256: {result['baseline_hash']}")
        print(f"Current SHA-256:  {result['current_hash']}")

        if result["differences"]:
            print("\nConfiguration differences:")

            for line in result["differences"]:
                print(line)

            return 2

        print("\nNo configuration drift detected.")
        return 0

    except (OSError, ValueError) as error:
        print(
            f"Configuration check failed: {error}",
            file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())