BEGIN;

INSERT INTO sam_memory_records (
    memory_id, scope, category, payload_ref, content_sha256,
    source_ref, source_sha256, consent_ref, consent_receipt_verified, purpose, created_at, expires_at
) VALUES (
    'fixture-memory-1', 'project', 'project_context',
    'local://sam/test/memory-1', repeat('a', 64),
    'repo:Ivan-VHS/SAM/README.md', repeat('b', 64),
    'consent:fixture-project-memory', TRUE, 'retain approved project context',
    TIMESTAMPTZ '2026-12-09 12:00:00+00',
    TIMESTAMPTZ '2027-01-08 12:00:00+00'
);

INSERT INTO sam_memory_tombstones (
    memory_id, actor, reason, requested_at, payload_ref, content_sha256
) VALUES (
    'fixture-memory-1', 'test-suite', 'user requested deletion',
    TIMESTAMPTZ '2026-12-10 12:00:00+00',
    'local://sam/test/memory-1', repeat('a', 64)
);

UPDATE sam_memory_records
SET state = 'revoked'
WHERE memory_id = 'fixture-memory-1';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM sam_memory_records
        WHERE memory_id = 'fixture-memory-1' AND state = 'revoked'
    ) THEN
        RAISE EXCEPTION 'memory revocation state was not recorded';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM sam_memory_tombstones
        WHERE memory_id = 'fixture-memory-1'
          AND physical_delete_state = 'requested'
          AND completed_at IS NULL
    ) THEN
        RAISE EXCEPTION 'physical deletion request must remain explicitly pending';
    END IF;

    BEGIN
        INSERT INTO sam_memory_records (
            memory_id, scope, category, payload_ref, content_sha256,
            source_ref, source_sha256, consent_ref, consent_receipt_verified, purpose, created_at, expires_at
        ) VALUES (
            'fixture-memory-remote', 'project', 'semantic',
            'https://remote.example/payload', repeat('c', 64),
            'fixture:source', repeat('d', 64), 'consent:fixture', TRUE,
            'must reject remote payload', NOW(), NOW() + INTERVAL '1 day'
        );
        RAISE EXCEPTION 'remote payload reference unexpectedly accepted';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END $$;

ROLLBACK;
