# SAM Gatehouse — Application Layers 2026

**Scope:** evolve the policy-first merge-control prototype into an operator product. Gatehouse remains fail-closed and never replaces GitHub protections or merges a pull request immediately.

## Operator surfaces

1. **Fleet Overview.** Connected repositories, provider status, last snapshot time, queue health, required checks and actionable stale-data warnings.
2. **PR Intake.** Pull request list, branch/base relationship, draft state, changed files, commit SHA and source freshness.
3. **Gate Inspector.** Explain each policy condition with source evidence, required approval count, check state, unresolved review threads, blocking labels and stable reason codes.
4. **Queue Planner.** Dependency graph, merge order, conflict candidates, affected test selection, concurrency limits and dry-run preview.
5. **Execution Desk.** Explicit auto-merge request, idempotency key, provider response, observed state and retry controls. Never offer an immediate merge action.
6. **Policy Studio.** Versioned rules, repository overrides, human-readable diff, simulation against historical snapshots and conformance results.
7. **Receipt and Audit Centre.** Immutable decision receipt, evidence freshness, actor, policy version, request ID, provider response and final observed outcome.
8. **Operations and recovery.** Rate-limit budget, reconnect flow, expired credential warning, retry queue, stuck lease recovery, health checks and redacted support export.

## Domain services and persistence

Eligibility stays a pure decision over a captured, versioned snapshot. Add bounded provider adapters, snapshot freshness validation, PR normalization, check/review aggregation, dependency planning, test-impact mapping, persistent queue leases, idempotency, receipt storage and audit export.

Versioned records: provider connection, repository target, pull-request snapshot, policy version, gate decision, queue entry, lease, auto-merge request, observed outcome and decision receipt.

## Safety invariants

Missing, stale or ambiguous checks/reviews fail closed. An auto-merge request is not a merge; observe and record the host result. Never use an immediate merge API or weaken branch protection. Never infer approval from an absent review payload. Replays are idempotent; provider errors remain visible. Secrets stay in the credential provider; logs redact tokens and private content.

## Main workflow

Connect provider → validate read scopes → select repository targets → inspect a PR → explain gate → dry-run queue → request auto-merge → observe outcome → archive receipt.

**Definition of complete:** an operator can understand every decision, recover safely from provider/network errors and audit every auto-merge request from evidence to final host state.