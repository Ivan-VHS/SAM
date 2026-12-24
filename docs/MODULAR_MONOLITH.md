# Modular Monolith Architecture — SAM

**Status:** Proposed integration baseline  
**Scope:** Supreme Auto-Merge (SAM), policy-first merge control plane  
**Relationship:** Complements `ARCHITECTURE.md`, `ECOSYSTEM_BOUNDARIES.md` and the merge-gate contract.

## Target shape

SAM is one policy and orchestration monolith with one production decision path. Intake, normalization, gate evaluation, queue planning, audit receipts and the GitHub adapter belong to one versioned product. GitHub remains the authority for branch protection and merge execution.

```text
PR Snapshot → Normalize → Evaluate → Explain
            → Plan Queue → Request Auto-Merge
            → Reconcile Host State → Decision Receipt
```

A modular monolith does not require a distributed microservice for every stage. A worker or persistence boundary may be isolated for reliability, but there is one canonical policy engine and one controlled actuator.

## Canonical module ownership

| Module | Owns | Must not own |
|---|---|---|
| Intake | PR, branch, check, review and rules snapshots | Merge decisions hidden in API parsing |
| Normalizer | Stable internal evidence model and freshness metadata | Invented or stale evidence |
| Merge Gate | Pure eligibility decision and stable reason codes | GitHub side effects |
| Change Graph | Dependencies, impacted components and evidence links | Unverified test-selection claims |
| Queue Planner | Ordering, leases, retries and conflict-aware plans | Immediate merge execution |
| GitHub Actuator | Sole production adapter allowed to request auto-merge | Direct merge or weakened protections |
| Reconciler | Observed accepted, queued, cancelled or completed host states | Fabricated success after a timeout |
| Decision Receipt | Policy version, evidence, requested action and observed outcome | Mutable or unaudited decisions |
| CLI / Dashboard | Inspect, explain and operate the same domain services | Alternate policy implementations |

## Monolith rules

1. Eligibility is a pure function of an immutable evidence snapshot and versioned `merge_gate.v1` policy.
2. Missing, stale or ambiguous required evidence fails closed with a stable explanation.
3. The actuator requests GitHub auto-merge only. It never issues an immediate merge, disables branch protection or bypasses required reviews/checks.
4. Requests and completed merges are distinct states. Timeouts remain unknown/pending until reconciliation.
5. Queue operations use leases, idempotency keys and durable receipts; retries cannot duplicate a side effect.
6. All interfaces use the same policy engine and evidence model. Reaper may provide an authoring/validation surface, but no adapter may independently decide eligibility.
7. One root verification command runs policy vectors, schema checks, persistence/recovery tests, adapter contract tests and end-to-end simulations.

## Migration gates

- **Inventory:** map existing policy definitions, queue stores, GitHub call sites, retry paths, dashboards and receipts.
- **Canonicalize:** choose one normative gate policy and one status model; keep old formats as versioned readers only when needed.
- **Integrate:** route every production request through the single actuator and reconciler.
- **Prove:** test missing evidence, stale checks, permission denial, duplicate delivery, rate limits, retries, lease expiry, timeouts and host reconciliation.
- **Release:** publish one SAM release with policy revision, adapter version, persistence schema and conformance evidence.

GitHub remains the merge authority. SAM's success means a request was accepted or reconciled as complete—not that a local planner declared success.
