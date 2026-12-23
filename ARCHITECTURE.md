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


## Modular-monolith realization contract

SAM is one policy-first merge control plane with one authoritative eligibility decision and one production GitHub auto-merge actuator. Intake, normalization, policy evaluation, queue planning, decision receipts and host reconciliation are cohesive modules of the same control product.

- Keep contracts/merge_gate.v1.json and the canonical Reaper policy semantics as the single normative eligibility contract; adapters and language implementations are conformance clients, not competing policy owners.
- Keep the Merge Gate pure and deterministic over a captured evidence snapshot. Queue state, leases, idempotency keys and decision receipts have one authoritative owner.
- Keep exactly one production GitHub actuator. It may request host auto-merge only; GitHub retains final merge authority and branch protection, approvals and required checks are never bypassed.
- CLI, services, queue adapters and language conformance implementations use the same contract and reason codes. They must not fork policy or persist shadow eligibility state.
- Compose the control plane through the existing product build and release paths. Reusable workflows are infrastructure adapters; keep their ownership explicit and avoid copying policy logic into each caller repository.
- Remove duplicate implementations only after cross-language conformance vectors, fail-closed tests, idempotent retry tests and host-reconciliation receipts pass.

A monolithization change is complete only when every adapter yields the same decision for the same snapshot and every external side effect is auditable, idempotent and reconciled with GitHub.
