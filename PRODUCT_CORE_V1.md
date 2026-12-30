# SAM — Policy-First Merge Control Plane

**Document type:** Product Core contract v1  
**Status:** Architecture target and consolidation guide. GitHub remains the authority for branch protection, required reviews and required status checks.

## Signature feature

SAM's defining feature is a **guarded, evidence-driven pull-request merge pipeline**. It decides whether a PR is eligible, plans queue order, requests GitHub auto-merge through one controlled actuator and reconciles the actual remote result.

## Canonical product flow

1. Read PR metadata, review state and required-check evidence from GitHub.
2. Evaluate one canonical fail-closed merge policy.
3. Produce an explainable eligibility decision with missing, stale or rejected evidence.
4. Plan a deterministic queue and assign idempotency keys to side-effecting operations.
5. Request GitHub auto-merge through the single guarded actuator.
6. Re-read the remote PR state and reconcile accepted, pending, merged, blocked or failed outcomes.
7. Store the decision receipt and reconciliation evidence.

## One delivery core

- **Policy core:** owns eligibility and decision semantics. Reaper remains the canonical owner of readable merge-policy definitions and versioned policy contracts.
- **Queue planner:** owns ordering, dependency and retry planning without bypassing eligibility.
- **GitHub actuator:** is the only owner of side-effecting merge requests and uses least-privilege permissions.
- **Reconciler and audit ledger:** own remote-state confirmation, idempotency records and decision receipts.
- **CLI and Control Center:** are adapters over the same decision, queue, actuator and reconciliation services.

## Integration rules

- Fail closed when required review/check evidence is missing, stale or ambiguous.
- An accepted API request is not a completed merge; only a confirmed remote state can close the workflow.
- Never bypass GitHub branch protection, approvals or required checks.
- Keep one actuator path for side effects; avoid parallel CLI, GUI or automation implementations.
- Use bounded pagination, explicit retry budgets and idempotency around all repeatable writes.
- Preserve the distinction between policy evaluation, action request and reconciliation.

## Acceptance gates

- Missing or stale evidence never yields an eligible decision.
- Replaying the same request does not duplicate side effects.
- Queue planning is deterministic for the same evidence snapshot.
- A successful actuator response is followed by remote-state reconciliation.
- Every decision can be explained from its policy version and evidence receipt.
- CLI and Control Center produce equivalent decisions from the same fixtures.

## Product boundary

SAM requests GitHub's auto-merge mechanism; it does not merge around repository rules or declare a PR merged merely because a request was accepted. The remote host remains authoritative.
