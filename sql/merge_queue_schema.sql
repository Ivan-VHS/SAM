CREATE TABLE IF NOT EXISTS fleet_automerge_targets (
    repo_full_name VARCHAR(255) PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    merge_method VARCHAR(32) NOT NULL DEFAULT 'squash',
    last_synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
