# Engineering Standard 2027 — SAM adoption

**Baseline:** [Ivan-VHS Engineering Standard 2027](https://github.com/Ivan-VHS/Reaper/blob/main/.github/ENGINEERING_STANDARD_2027.md), v1.0, 2026-12-28. This record supplements `AGENTS.md`, the merge-gate contract and the C001–C100 continuity doctrine.

## Repository-specific acceptance rules

1. SAM is the policy-first merge control plane. Reaper owns normative readable merge policy; `contracts/merge_gate.v1.json` is the versioned execution contract; SAM owns the single production GitHub auto-merge actuator.
2. Missing, stale, ambiguous or source-mismatched reviews/checks must fail closed. Never infer eligibility from a label, a green unrelated workflow or a stale commit SHA.
3. Request GitHub auto-merge only. Never perform an immediate merge or bypass host branch protection, required checks, approvals or review-thread resolution.
4. Every external side effect must have a stable idempotency key, a durable decision receipt and an explicit reconciliation path after timeout or retry.
5. Preserve exact head/base SHAs, policy revision, check-run identity, review state and actor identity in decision records.
6. Test duplicate events, out-of-order events, webhook retries, stale status, missing permissions, timeouts, rate limits, cancellation and partial API failure.
7. Keep one normative policy and one production actuator. Other language adapters are conformance fixtures, not competing controllers.

## Existing verification and first improvements

- Recursive tree snapshot: **742 entries**; **49** workflow definitions.
- Preserve the current continuity doctrine and contract tests. Ensure CI checks that the actuator only requests host auto-merge and never invokes immediate merge.
- Use integration tests with recorded API fixtures and explicit fake/real boundaries. Validate idempotency under replay before release.
- Audit workflow permissions: only the specific actuator should need write scopes; test and validation workflows should remain read-only.

## GitHub protection gap observed

The active API-visible main ruleset contains only a branch-deletion prohibition. It does not itself declare PR requirements, required status checks or a non-fast-forward prohibition. Classic branch protection could not be read by the connected integration (HTTP 403), so separate protection remains unverified.

**Required settings follow-up:** configure PRs, non-fast-forward/force-push prevention and stable CI checks for merge-gate conformance on `main`. Keep the host's checks authoritative; SAM must never self-certify a check it did not run.
