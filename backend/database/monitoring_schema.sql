CREATE TABLE IF NOT EXISTS device_samples (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sample_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    device TEXT NOT NULL,
    management_ip INET NOT NULL,

    poll_success BOOLEAN NOT NULL,
    uptime_ticks BIGINT,
    poll_duration_ms DOUBLE PRECISION,
    error TEXT
);

CREATE TABLE IF NOT EXISTS interface_samples (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    sample_id BIGINT NOT NULL
        REFERENCES device_samples(id) ON DELETE CASCADE,

    interface_index INTEGER NOT NULL,
    interface_name TEXT NOT NULL,
    operational_status INTEGER NOT NULL,

    in_octets NUMERIC(20, 0),
    out_octets NUMERIC(20, 0),

    in_errors BIGINT,
    out_errors BIGINT,

    in_bps DOUBLE PRECISION,
    out_bps DOUBLE PRECISION,

    speed_mbps BIGINT
);

CREATE INDEX IF NOT EXISTS idx_device_sample_time
ON device_samples (device, sample_time DESC);

CREATE INDEX IF NOT EXISTS idx_interface_sample
ON interface_samples (sample_id);