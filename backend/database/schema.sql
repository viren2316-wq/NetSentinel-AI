CREATE TABLE IF NOT EXISTS firewall_events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    event_time TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    source_ip INET NOT NULL,
    destination_ip INET NOT NULL,

    source_port INTEGER CHECK (
        source_port BETWEEN 0 AND 65535
    ),

    destination_port INTEGER CHECK (
        destination_port BETWEEN 0 AND 65535
    ),

    protocol VARCHAR(16) NOT NULL,

    action VARCHAR(10) NOT NULL CHECK (
        action IN ('ALLOW', 'BLOCK')
    ),

    device VARCHAR(100) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_firewall_event_time
ON firewall_events (event_time DESC);

CREATE INDEX IF NOT EXISTS idx_firewall_action
ON firewall_events (action);

CREATE INDEX IF NOT EXISTS idx_firewall_source
ON firewall_events (source_ip);

CREATE INDEX IF NOT EXISTS idx_firewall_destination
ON firewall_events (destination_ip);