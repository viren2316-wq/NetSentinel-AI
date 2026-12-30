CREATE TABLE IF NOT EXISTS syslog_events (

    id BIGSERIAL PRIMARY KEY,

    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    source_ip INET NOT NULL,

    device VARCHAR(100) NOT NULL,

    facility INTEGER,

    severity INTEGER,

    severity_name VARCHAR(30),

    reported_timestamp TEXT,

    tag TEXT,

    category VARCHAR(50),

    message TEXT NOT NULL,

    raw_message TEXT NOT NULL

);

CREATE INDEX IF NOT EXISTS idx_syslog_received
ON syslog_events (received_at DESC);

CREATE INDEX IF NOT EXISTS idx_syslog_severity
ON syslog_events (severity);

CREATE INDEX IF NOT EXISTS idx_syslog_device
ON syslog_events (device);