CREATE TABLE IF NOT EXISTS configuration_samples (
    id BIGSERIAL PRIMARY KEY,

    sample_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    device VARCHAR(100) NOT NULL,

    status VARCHAR(30) NOT NULL CHECK (
        status IN (
            'COMPLIANT',
            'DRIFT_DETECTED',
            'COLLECTION_ERROR'
        )
    ),

    baseline_hash CHAR(64),

    current_hash CHAR(64),

    differences TEXT NOT NULL DEFAULT '',

    error_message TEXT,

    test_marker BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_config_samples_device_time
ON configuration_samples (device, sample_time DESC);

CREATE OR REPLACE VIEW configuration_changes AS
WITH history AS (
    SELECT
        configuration_samples.*,

        LAG(status) OVER (
            PARTITION BY device, test_marker
            ORDER BY id
        ) AS previous_status,

        LAG(current_hash) OVER (
            PARTITION BY device, test_marker
            ORDER BY id
        ) AS previous_hash,

        LAG(baseline_hash) OVER (
            PARTITION BY device, test_marker
            ORDER BY id
        ) AS previous_baseline_hash

    FROM configuration_samples
)

SELECT *
FROM history
WHERE
    status IS DISTINCT FROM previous_status
    OR current_hash IS DISTINCT FROM previous_hash
    OR baseline_hash IS DISTINCT FROM previous_baseline_hash;