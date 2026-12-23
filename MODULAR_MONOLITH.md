# SAM — Modular Monolith Contract

**Status:** target architecture and migration gate; not a claim that every item is already implemented.

## Product boundary

SAM is one policy-first merge control plane. Its canonical eligibility policy, queue planning and decision evidence form one core. GitHub remains the authority for protected merge execution; SAM's only production side-effect path requests auto-merge and reconciles the host result.

## Canonical modules

1. **Intake** — normalized PR, branch, checks, reviews, labels and rules snapshot.
2. **Merge Gate** — pure eligibility decision with stable reason codes.
3. **Change Graph** — dependency and affected-component analysis.
4. **Queue Planner** — deterministic ordering, conflict prediction and test-impact plan.
5. **Policy Registry** — versioned canonical policy and conformance vectors.
6. **GitHub Actuator** — single host adapter permitted to request auto-merge.
7. **Decision Receipt** — policy, evidence, idempotency key, requested action and observed result.
8. **Operator Surfaces** — CLI, reports and dashboard over the same core.

Retained language implementations are adapters or conformance fixtures, not independent production controllers.

## Monolith rules

- Keep one normative merge policy and one canonical reason-code registry.
- Evaluate eligibility as a pure function of a captured, freshness-checked evidence snapshot.
- Unknown, stale or ambiguous evidence fails closed.
- Route every network-side effect through one authenticated, idempotent GitHub Actuator.
- Never issue an immediate merge or weaken repository protection; distinguish request accepted, queued and merged.
- Keep queue state and receipts durable; retries must not duplicate side effects.
- Reaper may author or validate the readable policy; GitHub owns protected merge execution.

## Build and verification gate

Build the core policy and queue planner once; all language adapters must pass the same conformance corpus. Required checks: golden eligibility vectors, stale-evidence and missing-check tests, idempotency/retry tests, queue-order and conflict fixtures, authorization tests, actuator contract tests and host reconciliation. External GitHub calls require isolated integration tests with explicit permissions.

## Migration sequence

1. Inventory every implementation, adapter, worker, workflow and policy copy.
2. Select one normative policy source and one conformance corpus.
3. Route CLI, dashboard and language adapters through the canonical policy contract.
4. Reduce production side effects to the single actuator and reconcile from host state.
5. Retire duplicate controllers only after language conformance and side-effect evidence pass.

## Acceptance invariants

- One policy authority and one production actuation path.
- Pure eligibility decisions are reproducible from their recorded inputs.
- Unknown evidence fails closed.
- A request is never reported as a completed merge without host confirmation.
- Every side effect is idempotent, authorized and auditable.
