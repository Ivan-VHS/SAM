-- SAM local-first memory ledger. Metadata only; payload bytes stay in a local store.
CREATE TABLE IF NOT EXISTS sam_memory_records (
    memory_id VARCHAR(96) PRIMARY KEY,
    scope VARCHAR(16) NOT NULL
        CHECK (scope IN ('session', 'project', 'profile')),
    category VARCHAR(24) NOT NULL
        CHECK (category IN ('preference', 'project_context', 'episodic', 'semantic')),
    payload_ref TEXT NOT NULL
        CHECK (payload_ref ~ '^local://[A-Za-z0-9._/-]+$')
        CHECK (payload_ref !~ '(^|/)\.\.(/|$)'),
    content_sha256 CHAR(64) NOT NULL
        CHECK (content_sha256 ~ '^[a-f0-9]{64}$'),
    source_ref TEXT NOT NULL CHECK (length(source_ref) BETWEEN 1 AND 1024),
    source_sha256 CHAR(64) NOT NULL
        CHECK (source_sha256 ~ '^[a-f0-9]{64}$'),
    consent_ref VARCHAR(256) NOT NULL CHECK (length(consent_ref) >= 3),
    consent_receipt_verified BOOLEAN NOT NULL CHECK (consent_receipt_verified = TRUE),
    purpose VARCHAR(512) NOT NULL CHECK (length(purpose) >= 3),
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    state VARCHAR(16) NOT NULL DEFAULT 'active'
        CHECK (state IN ('active', 'expired', 'revoked')),
    CHECK (expires_at > created_at),
    CHECK (expires_at <= created_at + INTERVAL '365 days')
);

CREATE INDEX IF NOT EXISTS sam_memory_active_expiry_idx
    ON sam_memory_records (expires_at)
    WHERE state = 'active';

CREATE INDEX IF NOT EXISTS sam_memory_scope_category_idx
    ON sam_memory_records (scope, category, created_at DESC)
    WHERE state = 'active';

CREATE TABLE IF NOT EXISTS sam_memory_tombstones (
    memory_id VARCHAR(96) PRIMARY KEY
        REFERENCES sam_memory_records(memory_id),
    actor VARCHAR(256) NOT NULL CHECK (length(actor) >= 1),
    reason TEXT NOT NULL CHECK (length(reason) >= 3),
    requested_at TIMESTAMPTZ NOT NULL,
    payload_ref TEXT NOT NULL CHECK (payload_ref ~ '^local://[A-Za-z0-9._/-]+$'),
    content_sha256 CHAR(64) NOT NULL CHECK (content_sha256 ~ '^[a-f0-9]{64}$'),
    physical_delete_state VARCHAR(16) NOT NULL DEFAULT 'requested'
        CHECK (physical_delete_state IN ('requested', 'confirmed', 'failed')),
    completed_at TIMESTAMPTZ,
    CHECK (
      (physical_delete_state = 'requested' AND completed_at IS NULL)
      OR (physical_delete_state IN ('confirmed', 'failed') AND completed_at IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS sam_memory_audit (
    audit_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    memory_id VARCHAR(96) NOT NULL,
    event_type VARCHAR(32) NOT NULL
        CHECK (event_type IN ('created', 'read', 'expired', 'revocation_requested', 'payload_deleted', 'deletion_failed')),
    actor VARCHAR(256) NOT NULL,
    consent_ref VARCHAR(256),
    details JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS sam_memory_audit_memory_time_idx
    ON sam_memory_audit (memory_id, created_at DESC);
