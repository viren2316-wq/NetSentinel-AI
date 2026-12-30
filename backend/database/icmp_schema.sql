CREATE TABLE IF NOT EXISTS icmp_samples (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    sample_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    probe_source TEXT NOT NULL,
    device TEXT NOT NULL,
    target_ip INET NOT NULL,

    status TEXT NOT NULL,

    packets_sent INTEGER,
    packets_received INTEGER,
    packet_loss DOUBLE PRECISION,

    min_latency_ms DOUBLE PRECISION,
    avg_latency_ms DOUBLE PRECISION,
    max_latency_ms DOUBLE PRECISION
);

CREATE INDEX IF NOT EXISTS idx_icmp_device_time
ON icmp_samples (device, sample_time DESC);