# DAK / Potreby session delivery gate v1

**Owner:** SAM — repository delivery evidence, PR eligibility and remote reconciliation.  
**Scope:** DAK PR #1301 and Potreby PR #212; corresponding branch-local companion changes are tracked separately.

## Required evidence

A session-contract change is not merge-ready merely because its source was committed. SAM must collect evidence for the exact PR head SHA and reject stale or missing results.

Required gates:

1. DAK C11 system-layer catalogue and authorization tests pass.
2. DAK C17 Potreby session-lease tests pass under the configured sanitizer job.
3. Reaper static checks and both interpreter/VM policy tests pass for the new lease policy.
4. Existing Potreby combat, HopeYouRise presentation and replay regressions pass.
5. The Potreby manifest and JSON schemas validate the same ABI major/minor and lease identity fields.
6. Cross-repository portfolio participation checks pass for the exact head SHA.
7. Review threads are resolved and branch protection's required reviews/status checks are satisfied.

## Fail-closed decision

Any pending, missing, cancelled, startup-failed or stale check blocks eligibility. A passing check for a previous commit does not satisfy a newer head. Workflow startup failure is not equivalent to a code-test failure and must be recorded as an infrastructure failure requiring diagnosis.

SAM may prepare a queue plan or request GitHub auto-merge only when the repository's configured protection and review policy permit it. An accepted auto-merge request is not a completed merge; remote PR state must be reconciled.

## Current status snapshot

The feature branches and Draft PRs are open. At the time this contract was authored, GitHub Actions had queued DAK checks; no hosted green result is claimed. The privileged native game-session provider and service supervisor are still gated and are not release-qualified.

## Evidence receipt fields

The accompanying schema defines the minimum receipt identity: repository, PR number, exact head SHA, check name, conclusion, event, and observation timestamp. Receipts are immutable audit evidence; they do not grant code-review approval.
