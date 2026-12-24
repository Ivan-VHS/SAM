# SAM — Unified Modular Monolith Target

**Status:** architecture migration proposal, v1  
**Baseline:** current `ARCHITECTURE.md`, Gatehouse policy model and host actuator boundary  
**Product boundary:** policy evaluation, merge planning, auto-merge requests and reconciliation.

## Target shape

One Gatehouse control plane with one deterministic policy path:

```text
GitHub / CI / Review Evidence
              |
             Intake
              |
       Snapshot Normalizer
              |
       Merge Gate (pure)
              |
    Explain + Change Graph
              |
         Queue Planner
              |
      GitHub Auto-Merge Actuator
              |
       Host State Reconciler
              |
        Decision Receipt
              |
       CLI / Dashboard / API
```

The system requests auto-merge and reconciles GitHub's outcome. GitHub remains the authority that executes protected merges.

## Module ownership

- **Intake:** normalized PR, branch, check, review and rules snapshots.
- **Normalizer:** freshness, identity and schema validation.
- **Merge Gate:** pure eligibility function and stable reason codes.
- **Change Graph:** dependencies, impact and affected components.
- **Queue Planner:** ordering, leases and conflict/test planning.
- **GitHub Actuator:** sole production path to request auto-merge.
- **Reconciler:** observes queued, cancelled and completed host state.
- **Decision Receipt:** policy version, evidence, action request and observed result.
- **Conformance Corpus:** shared test vectors for supported policy adapters.

## Monolithization rules

1. One normative merge policy and one eligibility implementation.
2. Decisions are reproducible from a captured snapshot plus policy version.
3. Missing, stale or ambiguous evidence fails closed with a reason.
4. Queue operations are persistent, leased and idempotent.
5. The actuator may request auto-merge only; it must not immediately merge, bypass protection or weaken rules.
6. Requested, accepted, queued, cancelled and completed are separate states.
7. All frontends and adapters use the same application facade and receipt model.
8. Reaper may be an authoring/validation adapter, not a competing production policy engine.

## Repository consolidation sequence

1. Inventory duplicate gate implementations, queue stores and host API call sites.
2. Select the canonical `merge_gate.v1` policy schema and pure evaluator.
3. Route CLI, dashboard and API through one Gatehouse service graph.
4. Funnel all production host mutations through the GitHub Actuator.
5. Unify idempotency keys, leases, retry handling and receipt persistence.
6. Reconcile real host state after every requested action; preserve unknown/pending on timeouts.
7. Remove alternate policy paths only after the shared conformance corpus passes.

## Acceptance gates

- Golden vectors prove deterministic gate decisions and reason codes.
- Unknown or stale evidence never grants eligibility.
- Duplicate retries do not create duplicate side effects.
- No production path calls an immediate merge endpoint.
- Receipts distinguish requests from observed host completion.
- Integration tests cover rate limits, timeouts, cancellation and branch-protection rejection.

## Safety of migration

Do not treat a successful API request as a completed merge. Do not bypass GitHub's branch protection or required reviews to achieve a “one-click” monolith.
