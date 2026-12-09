-- PostgreSQL 14+ schema. Apply with psql; all writes are idempotent.
CREATE TABLE IF NOT EXISTS fleet_automerge_targets (
    repo_full_name VARCHAR(255) PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    merge_method VARCHAR(16) NOT NULL DEFAULT 'squash'
        CHECK (merge_method IN ('squash', 'merge', 'rebase')),
    base_branches TEXT[] NOT NULL DEFAULT ARRAY['main']::TEXT[],
    last_synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (repo_full_name ~ '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$'),
    CHECK (cardinality(base_branches) > 0)
);

-- Upgrade the original v10 table without dropping existing repository records.
ALTER TABLE fleet_automerge_targets
    ADD COLUMN IF NOT EXISTS base_branches TEXT[] NOT NULL DEFAULT ARRAY['main']::TEXT[];
ALTER TABLE fleet_automerge_targets
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE TABLE IF NOT EXISTS merge_attempts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    repo_full_name VARCHAR(255) NOT NULL
        REFERENCES fleet_automerge_targets(repo_full_name),
    pull_request_number INTEGER NOT NULL CHECK (pull_request_number > 0),
    head_sha CHAR(40) NOT NULL CHECK (head_sha ~ '^[0-9a-f]{40}$'),
    base_branch VARCHAR(255) NOT NULL,
    merge_method VARCHAR(16) NOT NULL
        CHECK (merge_method IN ('squash', 'merge', 'rebase')),
    state VARCHAR(16) NOT NULL DEFAULT 'requested'
        CHECK (state IN ('requested', 'queued', 'merged', 'rejected', 'failed')),
    policy_version VARCHAR(32) NOT NULL DEFAULT 'sam-v11',
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    result_message TEXT,
    UNIQUE (repo_full_name, pull_request_number, head_sha),
    CHECK ((state IN ('merged', 'rejected', 'failed')) = (completed_at IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS merge_attempts_pending_idx
    ON merge_attempts (requested_at)
    WHERE state IN ('requested', 'queued');

CREATE TABLE IF NOT EXISTS merge_policy_audit (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    repo_full_name VARCHAR(255) NOT NULL,
    actor VARCHAR(255) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    policy_version VARCHAR(32) NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS merge_policy_audit_repo_time_idx
    ON merge_policy_audit (repo_full_name, created_at DESC);
