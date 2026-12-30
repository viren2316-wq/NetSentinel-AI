CREATE TABLE IF NOT EXISTS ids_alerts (
    id BIGSERIAL PRIMARY KEY,
    event_time TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ DEFAULT NOW(),

    source_ip INET NOT NULL,
    destination_ip INET NOT NULL,
    source_port INTEGER,
    destination_port INTEGER,
    protocol VARCHAR(20),

    signature_id INTEGER NOT NULL,
    signature TEXT NOT NULL,
    category TEXT,
    severity INTEGER,
    ids_action VARCHAR(20),

    interface_name VARCHAR(50),
    flow_id NUMERIC(20, 0),
    sensor VARCHAR(50) DEFAULT 'ns-ids',

    event_hash VARCHAR(64) UNIQUE NOT NULL,
    raw_event JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ids_event_time
ON ids_alerts (event_time DESC);

CREATE INDEX IF NOT EXISTS idx_ids_source_ip
ON ids_alerts (source_ip);

CREATE INDEX IF NOT EXISTS idx_ids_signature
ON ids_alerts (signature_id);

CREATE INDEX IF NOT EXISTS idx_ids_destination_port
ON ids_alerts (destination_port);