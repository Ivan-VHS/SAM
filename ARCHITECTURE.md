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


## Implementation map and verification evidence

**Document status:** architecture reference for the merge-control product. The C++ policy gate and Go orchestration tests are implementation slices; the remote GitHub host remains authoritative for the final merge state.

| Concern | Implementation or contract | Test or validation source |
|---|---|---|
| Pure merge admission gate | [src/cpp/MergeQueueGate.hpp](src/cpp/MergeQueueGate.hpp), [src/cpp/MergeQueueGate.cpp](src/cpp/MergeQueueGate.cpp) | [src/cpp/MergeQueueGateTests.cpp](src/cpp/MergeQueueGateTests.cpp) |
| Go merge-gate service | [cmd/mq-orchestrator/internal/mergegate](cmd/mq-orchestrator/internal/mergegate/) | [gate_test.go](cmd/mq-orchestrator/internal/mergegate/gate_test.go) |
| Canonical policy contract | [contracts/merge_gate.v1.json](contracts/merge_gate.v1.json) | Cross-language conformance sources under [neuro/reaper/tests](neuro/reaper/tests/) |
| Build and developer entry points | [Makefile](Makefile), [README.md](README.md) | The repository-specific test targets and CI workflows define the executable gate. |

The source and test paths were confirmed in the repository tree on 2026-12-30. This edit did not run C++, Go or Reaper conformance suites. A local gate test proves only its test inputs; it does not establish that a GitHub-side merge request was accepted or completed.

## Queue and host-reconciliation state

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> OpenReview: PR opened for review
    OpenReview --> Rejected: checks, approval or policy missing
    OpenReview --> QueuedLocked: all admission gates satisfied
    QueuedLocked --> Rejected: lease expires or evidence becomes stale
    QueuedLocked --> AutoMergeRequested: actuator requests host auto-merge
    AutoMergeRequested --> Pending: host has not completed the merge
    AutoMergeRequested --> Cancelled: host or policy cancels request
    Pending --> Merged: host reports merged
    Merged --> Released: release evidence is recorded
    Rejected --> [*]
    Cancelled --> [*]
    Released --> [*]
```

- **Missing or stale evidence:** fail closed. Do not treat absent checks, stale reviews or unknown ruleset state as approval.
- **Approval floor:** an unset or zero required-approval value must not remove the configured minimum review requirement.
- **Unresolved review threads or blocking labels:** reject queue admission until the condition is explicitly cleared.
- **Concurrent workers:** leases and idempotency keys must prevent duplicate side effects; retrying a timed-out request must first reconcile its host state.
- **Host timeout:** retain an unknown/pending result. A request acknowledgement is not a merge.
- **Permission mismatch:** reject the operation when repository auto-merge is disabled or the selected merge method is not allowed.

SAM may request GitHub auto-merge through its guarded actuator. It must not merge immediately, bypass required reviews/checks, alter branch protection or claim a release before host evidence confirms the resulting state.
