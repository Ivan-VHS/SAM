\set ON_ERROR_STOP on
BEGIN;

TRUNCATE sam_effect_reservations, sam_capability_sequences, sam_capability_grants RESTART IDENTITY;

INSERT INTO sam_capability_grants(
    grant_id, principal_id, resource_id, object_id, object_generation,
    operation, range_start, range_end, expires_at, operation_quota, byte_quota
) VALUES (
    '00000000-0000-0000-0000-000000000101',
    'sam-test', 'storage/log', 'file-1', 7,
    'filesystem.read', 0, 128, '2099-01-01T00:00:00Z', 2, 64
);

DO $$
DECLARE
    reservation bigint;
    denied boolean := false;
BEGIN
    reservation := sam_reserve_effect(
        '00000000-0000-0000-0000-000000000101',
        'sam-test', 'storage/log', 'file-1', 7,
        'filesystem.read', 0, 32, 1, 16,
        '2028-01-01T00:00:00Z'
    );
    IF reservation <= 0 THEN RAISE EXCEPTION 'reservation id must be positive'; END IF;

    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'attacker', 'storage/log', 'file-1', 7,
            'filesystem.read', 0, 16, 2, 8,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'wrong principal must be denied'; END IF;

    denied := false;
    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'sam-test', 'storage/log', 'file-1', 8,
            'filesystem.read', 0, 16, 2, 8,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'wrong object generation must be denied'; END IF;

    denied := false;
    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'sam-test', 'storage/log', 'file-1', 7,
            'filesystem.write', 0, 16, 2, 8,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'operation mismatch must be denied'; END IF;

    denied := false;
    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'sam-test', 'storage/log', 'file-1', 7,
            'filesystem.read', 96, 160, 2, 8,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'out-of-range request must be denied'; END IF;

    denied := false;
    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'sam-test', 'storage/log', 'file-1', 7,
            'filesystem.read', 0, 16, 1, 8,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'replayed sequence must be denied'; END IF;

    denied := false;
    BEGIN
        PERFORM sam_reserve_effect(
            '00000000-0000-0000-0000-000000000101',
            'sam-test', 'storage/log', 'file-1', 7,
            'filesystem.read', 0, 32, 3, 64,
            '2028-01-01T00:00:00Z'
        );
    EXCEPTION WHEN insufficient_privilege THEN denied := true;
    END;
    IF NOT denied THEN RAISE EXCEPTION 'quota exhaustion must be denied'; END IF;
END;
$$;

DO $$
BEGIN
    IF (SELECT count(*) FROM sam_effect_reservations) <> 1 THEN
        RAISE EXCEPTION 'denied requests must not create reservations';
    END IF;
    IF (SELECT operation_count FROM sam_capability_grants
        WHERE grant_id = '00000000-0000-0000-0000-000000000101') <> 1 THEN
        RAISE EXCEPTION 'denied requests must not consume operation quota';
    END IF;
END;
$$;

ROLLBACK;
