# Repository change-plan implementation — wave 1

**Date:** 2026-12-28  
**Branch:** `maintenance/plan-wave-1-20261228`  
**Scope:** Fail-closed GitHub merge eligibility and auditable decisions.

## Ownership boundaries

SAM remains the only GitHub merge actuator in the project family. Reaper may author/validate policy, Builder-UPT may produce local build/package receipts, and SAM decides whether GitHub auto-merge may be requested. Credentials and merge authority do not move into Reaper or Builder-UPT.

## Wave 1 acceptance

- [ ] Treat unknown review, status-check, branch-protection or draft-state data as non-eligible.
- [ ] Bind each eligibility decision to the exact PR head SHA and policy version.
- [ ] Make queue requests idempotent and reconcile after timeouts before retrying.
- [ ] Apply bounded retry/backoff to rate limits and transient API errors; permission failures stay non-eligible.
- [ ] Persist a decision receipt with checks, approvals, request ID, actuator result and reconciliation state.
- [ ] Reject unsupported policy schema versions and unknown required fields.
- [ ] Keep GitHub branch protection and required checks authoritative; never bypass them.

## Existing verification entry points

```sh
make fleet-audit
make test-ecosystem-audit
```

Tests must use mocks/sandbox fixtures. Production tokens must not be used in integration-test workflows.
