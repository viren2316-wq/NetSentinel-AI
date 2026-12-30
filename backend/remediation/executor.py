import argparse
import json
import os
import pwd
import re
import subprocess
import time

from datetime import datetime, timezone
from pathlib import Path

from psycopg.rows import dict_row
from backend.database.connection import connect_database


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ACTOR = pwd.getpwuid(os.getuid()).pw_name

TARGET = "ns-webserver"

ACTION = "START_LAB_WEBSERVER"


def audit(cursor, request_id, event, details):

    cursor.execute("""
        INSERT INTO remediation_audit (
            request_id,
            event,
            actor,
            details
        )
        VALUES (%s, %s, %s, %s)
    """, (request_id, event, ACTOR, details))


def get_request(request_id):

    with connect_database() as conn:

        with conn.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute("""
                SELECT *,
                    expires_at > NOW() AS valid
                FROM remediation_requests
                WHERE id = %s
            """, (request_id,))

            return cursor.fetchone()


def claim_request(request_id):

    with connect_database() as conn:

        with conn.transaction():

            with conn.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute("""
                    SELECT *,
                        expires_at > NOW() AS valid

                    FROM remediation_requests

                    WHERE id = %s

                    FOR UPDATE

                """, (request_id,))

                request = cursor.fetchone()

                if not request:
                    return False

                if request["status"] != "PENDING":
                    return False

                if not request["valid"]:

                    cursor.execute("""
                        UPDATE remediation_requests
                        SET status = 'EXPIRED'
                        WHERE id = %s
                    """, (request_id,))

                    audit(
                        cursor,
                        request_id,
                        "EXPIRED",
                        "Approval window expired"
                    )

                    return False

                if (
                    request["action"] != ACTION
                    or request["target"] != TARGET
                ):
                    return False

                cursor.execute("""
                    SELECT
                        status,

                        sample_time BETWEEN
                            NOW() - INTERVAL '30 seconds'
                            AND NOW() AS fresh

                    FROM icmp_samples

                    WHERE device = 'ns-webserver'

                    ORDER BY sample_time DESC, id DESC

                    LIMIT 2
                """)

                samples = cursor.fetchall()

                if (
                    len(samples) < 2
                    or not all(
                        sample["fresh"]
                        and sample["status"] == "UNREACHABLE"
                        for sample in samples
                    )
                ):

                    cursor.execute("""
                        UPDATE remediation_requests
                        SET status = 'REJECTED',
                            completed_at = NOW(),
                            result = 'Outage no longer verified'
                        WHERE id = %s
                    """, (request_id,))

                    audit(
                        cursor,
                        request_id,
                        "PRECONDITION_FAILED",
                        "Fresh outage evidence is missing"
                    )

                    return False

                cursor.execute("""
                    UPDATE remediation_requests

                    SET status = 'EXECUTING',
                        approved_at = NOW(),
                        approved_by = %s

                    WHERE id = %s

                """, (ACTOR, request_id))

                audit(
                    cursor,
                    request_id,
                    "APPROVED",
                    "Explicit administrator approval received"
                )

                audit(
                    cursor,
                    request_id,
                    "EXECUTION_STARTED",
                    ACTION
                )

    return True


def docker_command(arguments, timeout=30):

    result = subprocess.run(
        [
            "/usr/bin/sudo",
            "-n",
            "/usr/bin/docker",
            *arguments
        ],

        capture_output=True,
        text=True,
        timeout=timeout,
        check=True
    )

    return result.stdout.strip()


def inspect_container():

    template = (
        '{"state":{{json .State.Status}},'
        '"id":{{json .Id}},'
        '"service":{{json (index .Config.Labels '
        '"com.docker.compose.service")}},'
        '"working_dir":{{json (index .Config.Labels '
        '"com.docker.compose.project.working_dir")}}}'
    )

    result = docker_command([
        "inspect",
        "--format",
        template,
        TARGET
    ])

    return json.loads(result)


def restore_webserver():

    container = inspect_container()

    if container["service"] != "webserver":
        raise RuntimeError("Unexpected Compose service")

    if not container["working_dir"]:
        raise RuntimeError("Missing Compose project identity")

    if Path(container["working_dir"]).resolve() != PROJECT_ROOT:
        raise RuntimeError("Container is outside this project")

    if container["state"] not in {"exited", "created"}:
        raise RuntimeError(
            "Container is not stopped. No recovery performed."
        )

    container_id = container["id"]

    if not re.fullmatch(r"[a-f0-9]{64}", container_id):
        raise RuntimeError("Invalid container identity")

    docker_command(["start", container_id])

    updated = inspect_container()

    if (
        updated["id"] != container_id
        or updated["state"] != "running"
    ):
        raise RuntimeError(
            "Container startup could not be verified"
        )

    return datetime.now(timezone.utc)


def verify_recovery(started_at):

    deadline = time.monotonic() + 40

    while time.monotonic() < deadline:

        with connect_database() as conn:

            with conn.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute("""
                    SELECT status, sample_time

                    FROM icmp_samples

                    WHERE device = 'ns-webserver'
                      AND sample_time >= %s

                    ORDER BY sample_time DESC, id DESC

                    LIMIT 1

                """, (started_at,))

                sample = cursor.fetchone()

        if sample and sample["status"] == "REACHABLE":
            return True

        time.sleep(2)

    return False


def finish_request(request_id, status, result):

    with connect_database() as conn:

        with conn.transaction():

            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE remediation_requests

                    SET status = %s,
                        completed_at = NOW(),
                        result = %s

                    WHERE id = %s
                      AND status = 'EXECUTING'

                """, (status, result, request_id))

                if cursor.rowcount == 1:

                    audit(
                        cursor,
                        request_id,
                        status,
                        result
                    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "request_id",
        type=int
    )

    args = parser.parse_args()

    if os.geteuid() == 0:
        print("Run this program as your normal user, not root.")
        return

    request = get_request(args.request_id)

    if not request:
        print("Recovery request not found.")
        return

    if (
        request["status"] != "PENDING"
        or not request["valid"]
    ):
        print("Request is not pending or has expired.")
        return

    if (
        request["action"] != ACTION
        or request["target"] != TARGET
    ):
        print("Unsupported recovery action.")
        return

    print("\nNetSentinel Administrator Approval")
    print("---------------------------------")
    print(f"Request ID: {request['id']}")
    print(f"Target: {request['target']}")
    print(f"Action: {request['action']}")
    print(f"Reason: {request['reason']}")
    print(f"Expires: {request['expires_at']}")

    expected = f"APPROVE {args.request_id}"

    confirmation = input(
        f"\nType {expected} to authorize: "
    )

    if confirmation != expected:
        print("Approval cancelled. No action executed.")
        return

    try:

        subprocess.run(
            ["/usr/bin/sudo", "-v"],
            check=True,
            timeout=90
        )

    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired
    ):

        print("Administrator authorization failed.")
        return

    if not claim_request(args.request_id):
        print("Recovery preconditions failed. No action executed.")
        return

    try:

        print("Starting authorized lab web server...")

        started_at = restore_webserver()

        print("Container is running.")
        print("Waiting for a fresh monitoring sample...")

        if verify_recovery(started_at):

            status = "SUCCEEDED"

            result = (
                "Web server started and fresh ICMP "
                "reachability confirmed"
            )

        else:

            status = "FAILED"

            result = (
                "Container started, but ICMP recovery "
                "could not be verified"
            )

    except KeyboardInterrupt:

        status = "FAILED"

        result = (
            "Execution interrupted. "
            "Manual state verification required."
        )

    except Exception as error:

        status = "FAILED"

        result = str(error)

    finish_request(
        args.request_id,
        status,
        result
    )

    print(f"\nResult: {status}")
    print(result)


if __name__ == "__main__":
    main()