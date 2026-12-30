from fastapi import APIRouter, Query, HTTPException

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.api.main import fetch_rows
from backend.database.connection import connect_database


router = APIRouter(
    prefix="/api/remediation",
    tags=["Remediation"]
)


@router.get("/requests")
def remediation_requests(
    limit: int = Query(default=20, ge=1, le=100)
):

    query = """
        SELECT *
        FROM remediation_requests
        ORDER BY created_at DESC
        LIMIT %s
    """

    return fetch_rows(query, (limit,))


@router.post("/propose")
def propose_remediation():

    evidence_query = """
        SELECT
            device,
            status,
            sample_time,

            sample_time BETWEEN
                NOW() - INTERVAL '30 seconds'
                AND NOW() AS fresh

        FROM icmp_samples

        WHERE device = 'ns-webserver'

        ORDER BY sample_time DESC, id DESC

        LIMIT 2
    """

    with connect_database() as conn:

        with conn.transaction():

            with conn.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute(evidence_query)

                samples = cursor.fetchall()

                if (
                    len(samples) < 2
                    or not all(
                        sample["fresh"]
                        and sample["status"] == "UNREACHABLE"
                        for sample in samples
                    )
                ):
                    raise HTTPException(
                        status_code=409,
                        detail=(
                            "Two fresh unreachable samples "
                            "are required"
                        )
                    )

                evidence = [

                    {
                        "device": sample["device"],
                        "status": sample["status"],
                        "sample_time":
                            sample["sample_time"].isoformat()
                    }

                    for sample in samples
                ]

                cursor.execute("""
                    WITH expired AS (

                        UPDATE remediation_requests

                        SET status = 'EXPIRED'

                        WHERE status = 'PENDING'
                          AND expires_at <= NOW()

                        RETURNING id

                    )

                    INSERT INTO remediation_audit (
                        request_id,
                        event,
                        actor,
                        details
                    )

                    SELECT
                        id,
                        'EXPIRED',
                        'proposal_service',
                        'Approval window expired'

                    FROM expired
                """)

                cursor.execute("""
                    INSERT INTO remediation_requests (
                        action,
                        target,
                        reason,
                        evidence
                    )

                    VALUES (
                        'START_LAB_WEBSERVER',
                        'ns-webserver',
                        'Two consecutive unreachable samples',
                        %s
                    )

                    ON CONFLICT (action, target)

                    WHERE status IN (
                        'PENDING',
                        'EXECUTING'
                    )

                    DO NOTHING

                    RETURNING id, status, expires_at

                """, (Jsonb(evidence),))

                request = cursor.fetchone()

                if request is None:
                    raise HTTPException(
                        status_code=409,
                        detail="An active recovery request exists"
                    )

                cursor.execute("""
                    INSERT INTO remediation_audit (
                        request_id,
                        event,
                        actor,
                        details
                    )

                    VALUES (
                        %s,
                        'PROPOSED',
                        'proposal_service',
                        'Awaiting local administrator approval'
                    )

                """, (request["id"],))

    return request


@router.get("/audit")
def remediation_audit(
    limit: int = Query(default=30, ge=1, le=100)
):

    query = """
        SELECT *
        FROM remediation_audit
        ORDER BY event_time DESC
        LIMIT %s
    """

    return fetch_rows(query, (limit,))