# SAM — Gatehouse Merge Control Architecture

## Product identity

**SAM is a policy-first merge control plane.** It evaluates pull-request evidence, plans safe queue progression and requests the repository host's auto-merge mechanism. It does not replace GitHub's merge engine or bypass required reviews, checks and repository rules.

The new organizing idea is **Gatehouse**:

`Observe → Evaluate → Explain → Queue → Request Auto-Merge → Verify Host Result`

## Domain vocabulary

| Canonical name | Responsibility |
|---|---|
| **Intake** | Normalized PR, branch, check, review and repository-rule snapshot. |
| **Merge Gate** | Deterministic eligibility decision with reason codes. |
| **Change Graph** | Dependency and affected-component relationships used for queue planning. |
| **Queue Planner** | Ordering, conflict prediction and speculative test scheduling. |
| **GitHub Actuator** | The only production adapter permitted to request auto-merge. |
| **Decision Receipt** | Immutable snapshot of evidence, policy version, requested action and observed host result. |
| **Conformance Corpus** | Shared test vectors for every supported language adapter. |

## Simplify the implementation portfolio

The repository currently mirrors policy behavior across many languages. That is useful as a conformance experiment but must not create fifteen production controllers. Keep one normative policy contract and one production control path. Other language implementations are optional adapters or conformance fixtures; remove them from release builds unless they have a real supported consumer and independent maintenance value.

The policy source remains explicit and versioned. Reaper may be used as a readable authoring/validation surface, but SAM's release behavior is anchored to a reviewed, machine-readable `merge_gate.v1` contract and conformance vectors. No runtime dependency on the entire Reaper toolchain is required for the basic merge decision.

## Safety and state model

Eligibility is a pure function of a captured snapshot and a policy version. Missing, stale or ambiguous check/review data fails closed with a reason. Queue state is persisted with idempotency keys and leases so retries cannot duplicate side effects. The GitHub Actuator requests auto-merge only; it never issues an immediate merge command or weakens branch protection.

A request is not a merge. SAM must observe the host's later state and record whether the request was accepted, remained queued, was cancelled or completed. A timeout produces an unknown/pending result, never a fabricated success.

## Ownership boundaries

SAM owns PR eligibility, merge queue planning, policy evidence and the GitHub auto-merge request. GitHub owns the actual protected merge. CI providers own check execution. Reaper owns language semantics. No repository-wide global state or shared mutable singleton is required.

## First vertical slice

1. Freeze `merge_gate.v1` and stable reason codes.
2. Make one pure eligibility engine consume a captured PR snapshot.
3. Add a single GitHub Actuator with dry-run and idempotent auto-merge request.
4. Persist Decision Receipts and reconcile host outcomes.
5. Reduce language adapters to those with a real runtime consumer; run all retained adapters against the same conformance corpus.
6. Test missing checks, stale reviews, retries, rate limits, cancellation and host-side policy rejection.

## Invariants

- No bypass of GitHub branch protection or required review/check policy.
- Auto-merge request and completed merge are distinct states.
- Unknown evidence fails closed.
- Every side effect has an idempotency key and receipt.
- Policy decisions are reproducible from their input snapshot and policy version.


## Ivan-VHS portfolio architecture

This repository follows the [Ivan-VHS System Architecture v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md). Its local layer and ownership map is recorded in [docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md](docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md), with the machine-readable profile at [.vhs/repository-architecture.v1.json](.vhs/repository-architecture.v1.json). These are architecture and path maps, not claims that every planned capability is already implemented.
