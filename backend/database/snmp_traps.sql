CREATE TABLE IF NOT EXISTS snmp_trap_events (

    id BIGSERIAL PRIMARY KEY,

    received_at TIMESTAMPTZ DEFAULT NOW(),

    source_ip INET NOT NULL,

    device VARCHAR(100) NOT NULL,

    trap_oid TEXT NOT NULL,

    trap_name TEXT NOT NULL,

    severity VARCHAR(20),

    category VARCHAR(50),

    test_marker BOOLEAN DEFAULT FALSE,

    raw_varbinds TEXT NOT NULL

);

CREATE INDEX IF NOT EXISTS idx_snmp_trap_received
ON snmp_trap_events (received_at DESC);

CREATE INDEX IF NOT EXISTS idx_snmp_trap_oid
ON snmp_trap_events (trap_oid);