CREATE TABLE IF NOT EXISTS security_notifications (

    id BIGSERIAL PRIMARY KEY,

    event_key TEXT UNIQUE NOT NULL,

    category VARCHAR(50) NOT NULL,

    priority VARCHAR(20) DEFAULT 'REVIEW',

    title TEXT NOT NULL,

    message TEXT NOT NULL,

    observed_at TIMESTAMPTZ NOT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    acknowledged_at TIMESTAMPTZ,

    details JSONB NOT NULL

);

CREATE INDEX IF NOT EXISTS idx_notifications_created
ON security_notifications (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_notifications_unread
ON security_notifications (created_at DESC)
WHERE acknowledged_at IS NULL;