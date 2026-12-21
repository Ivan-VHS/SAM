# SAM — System Core

**SAM** is a policy-first merge control plane. **Gatehouse** evaluates pull-request evidence, plans queue progression and requests the host's auto-merge mechanism; GitHub remains the merge authority.

## One control graph

```text
Observe → Normalize → Evaluate → Explain → Queue
       → Request Auto-Merge → Reconcile Host Result
```

## Compact domain model

| Core part | Responsibility |
|---|---|
| **Intake** | Normalized PR, branch, checks, reviews and rules snapshot. |
| **Merge Gate** | Pure eligibility decision with stable reason codes. |
| **Change Graph** | Dependencies, affected components and impact. |
| **Queue Planner** | Ordering, conflict prediction and speculative test planning. |
| **GitHub Actuator** | Sole production adapter allowed to request auto-merge. |
| **Decision Receipt** | Policy, evidence, requested action and observed host result. |
| **Conformance Corpus** | Shared test vectors for retained language adapters. |

## Policy and state

Eligibility is a pure function of a captured snapshot and versioned `merge_gate.v1` policy. Missing, stale or ambiguous checks/reviews fail closed with a reason. Queue state uses leases and idempotency keys; retries must not duplicate side effects. The GitHub Actuator requests auto-merge only—it never issues an immediate merge or weakens branch protection. A request is not a merge: accepted, queued, cancelled and completed states are reconciled from the host. A timeout remains unknown/pending, never fabricated success.

Maintain one normative policy and one production control path. Reaper may be a readable authoring/validation surface. Other language implementations are optional adapters or conformance fixtures; keep them in release builds only when a supported consumer justifies their maintenance.

## Product and ownership

Gatehouse is CLI-first: PR intake, gate/reason inspection, queue planning, change graph, conformance and receipt review. SAM owns eligibility, queue plans, policy evidence and auto-merge requests. GitHub owns protected merge execution; CI providers own checks; Reaper owns language semantics. No global mutable singleton is required.

## Verification and invariants

Production readiness requires authenticated adapters, evidence freshness, persistent idempotent queues, recovery, audit receipts, rate-limit handling and controlled end-to-end tests.

- Unknown evidence fails closed.
- Requests and completed merges are distinct states.
- Every side effect has an idempotency key and receipt.
- Decisions are reproducible from snapshot plus policy version.
- Repository protection is never bypassed.
