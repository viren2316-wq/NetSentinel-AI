CREATE TABLE IF NOT EXISTS remediation_requests (

    id BIGSERIAL PRIMARY KEY,

    action TEXT NOT NULL
        CHECK (action = 'START_LAB_WEBSERVER'),

    target TEXT NOT NULL
        CHECK (target = 'ns-webserver'),

    reason TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (
            status IN (
                'PENDING',
                'EXECUTING',
                'SUCCEEDED',
                'FAILED',
                'REJECTED',
                'EXPIRED'
            )
        ),

    evidence JSONB NOT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    expires_at TIMESTAMPTZ NOT NULL
        DEFAULT (NOW() + INTERVAL '10 minutes'),

    approved_at TIMESTAMPTZ,

    approved_by TEXT,

    completed_at TIMESTAMPTZ,

    result TEXT

);

CREATE UNIQUE INDEX IF NOT EXISTS idx_active_remediation
ON remediation_requests (action, target)
WHERE status IN ('PENDING', 'EXECUTING');


CREATE TABLE IF NOT EXISTS remediation_audit (

    id BIGSERIAL PRIMARY KEY,

    request_id BIGINT NOT NULL
        REFERENCES remediation_requests(id),

    event TEXT NOT NULL,

    actor TEXT NOT NULL,

    event_time TIMESTAMPTZ DEFAULT NOW(),

    details TEXT

);