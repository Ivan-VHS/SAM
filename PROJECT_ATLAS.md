# Project Atlas — SAM

> A control-plane map connecting pull-request evidence, policy decisions, queue execution, provider actions and auditable receipts.

**Mission.** Polyglot repository-policy and merge-queue control plane. SAM combines provider snapshots, deterministic merge policy, dependency-aware planning, narrowly scoped GitHub actions and audit receipts.

## Start here

[README](README.md) · [Architecture](ARCHITECTURE.md) · [Product system](PRODUCT_SYSTEM.md) · [Control Center](control-center/index.html) · [Component catalogue](control-center/catalog.json) · [Repository matrix](ecosystem-repository-matrix.v1.json) · [CI](https://github.com/Ivan-VHS/SAM/actions)

## Merge decision spine

```mermaid
flowchart LR
    N0["PR intake and snapshots"]
    N1["Merge gate contract"]
    N2["Affected-change graph"]
    N3["Queue planner"]
    N4["GitHub provider adapter"]
    N5["Decision and memory ledger"]
    N6["Polyglot conformance and CI"]
    N0 --> N1
    N1 --> N2
    N2 --> N3
    N3 --> N4
    N4 --> N5
    N5 --> N6
    C["Required CI checks"] -. "mandatory; never skipped by prediction" .-> N1
```

| Stage | Source | Responsibility |
|---|---|---|
| PR intake and snapshots | [`src`](src) | Collect the PR head, base, author, branch, labels, approvals and check state. |
| Merge gate contract | [`contracts/merge_gate.v1.json`](contracts/merge_gate.v1.json) | Evaluate eligibility with explicit reason codes and fail-closed behavior. |
| Affected-change graph | [`src/rust/affected_graph.rs`](src/rust/affected_graph.rs) | Explain impacted components and dependency/conflict relationships. |
| Queue planner | [`cmd/mq-orchestrator/main.go`](cmd/mq-orchestrator/main.go) | Order eligible work with dependencies, leases and idempotency. |
| GitHub provider adapter | [`scripts/fleet_automerge.sh`](scripts/fleet_automerge.sh) | Perform narrowly scoped provider reads and auto-merge requests. |
| Decision and memory ledger | [`cmd/mq-orchestrator/memory_ledger.go`](cmd/mq-orchestrator/memory_ledger.go) | Persist decisions, provider snapshots and auditable receipts. |
| Polyglot conformance and CI | [`Ecosystem.Contracts.SmokeTests`](Ecosystem.Contracts.SmokeTests) | Keep policy behavior consistent across language adapters. |

## Safety and correctness invariants

- **Snapshot freshness:** approvals, checks, branch state and policy evidence must be bound to the exact PR head SHA.
- **Policy is pure:** the merge gate returns a decision and reason codes; it does not itself perform provider writes.
- **Prediction is advisory:** affected-test selection may add focused checks, but it must never remove or replace required CI checks.
- **Queue operations are idempotent:** retries, leases and cancellation must not duplicate merge requests or corrupt queue state.
- **Provider writes are narrow:** request host auto-merge only after eligibility; no direct merge, force-push or branch-protection bypass.
- **GitHub is final arbiter:** SAM records and observes the host result; a locally successful request is not proof that the PR merged.
- **Receipts are immutable evidence:** preserve policy version, PR head SHA, provider snapshot and decision reasons.

## Component constellation

The [Control Center catalogue](control-center/catalog.json) is the authoritative register for intake, merge gate policy, queue planner, affected-change graph, predictive test impact, review snapshots, GitHub adapter, auto-merge actuator, memory ledger, decision receipts, CLI, SQL and polyglot contracts.

## Verification route

- [Control Center catalogue validator](control-center/validate.py)
- [Repository completeness verifier](tools/verify_repository_completeness.py)
- [Merge-gate contract](contracts/merge_gate.v1.json)
- [Polyglot contract smoke tests](Ecosystem.Contracts.SmokeTests)
- [Auto-merge adapter tests](scripts/test_fleet_automerge.sh)
- [CI and recorded results](https://github.com/Ivan-VHS/SAM/actions)

The Atlas explains how the parts fit together; current PR eligibility and merge status must always be read from fresh provider evidence.

---
*Atlas schema: v1 · Repository: `Ivan-VHS/SAM` · Updated: 2026-12-27*
