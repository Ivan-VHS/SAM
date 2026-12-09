BEGIN;

INSERT INTO fleet_automerge_targets (repo_full_name, enabled, merge_method, base_branches)
VALUES ('Ivan-VHS/SAM', TRUE, 'squash', ARRAY['main'])
ON CONFLICT (repo_full_name) DO UPDATE
SET enabled = EXCLUDED.enabled,
    merge_method = EXCLUDED.merge_method,
    base_branches = EXCLUDED.base_branches;

INSERT INTO merge_attempts (
    repo_full_name, pull_request_number, head_sha, base_branch, merge_method
)
VALUES (
    'Ivan-VHS/SAM', 1, repeat('a', 40), 'main', 'squash'
)
ON CONFLICT (repo_full_name, pull_request_number, head_sha) DO NOTHING;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM merge_attempts
        WHERE repo_full_name = 'Ivan-VHS/SAM'
          AND pull_request_number = 1
          AND head_sha = repeat('a', 40)
    ) THEN
        RAISE EXCEPTION 'merge receipt idempotency smoke test failed';
    END IF;
END $$;

ROLLBACK;
