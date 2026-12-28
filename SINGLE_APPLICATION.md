# One Program Contract — SAM

**Target product:** SAM Gatehouse  
**Canonical executable:** `cmd/mq-orchestrator`  
**Application boundary:** one policy-first GitHub delivery control plane.

## Composition

One service graph owns the complete guarded workflow:

1. Intake — pull-request, branch, CI, review and rules evidence.
2. Snapshot Normalizer — identity, schema and freshness checks.
3. Merge Gate — the pure eligibility evaluator and stable reason codes.
4. Change Graph — dependencies and impact.
5. Queue Planner — ordering, leases and conflict/test planning.
6. GitHub Actuator — the sole production path for auto-merge requests.
7. Reconciler — observed remote state and completion.
8. Decision Receipt — policy version, evidence, action and observed result.
9. CLI, dashboard and API — projections over the same application services.

## Single-program rules

- There is one normative merge policy and one eligibility implementation.
- Missing, stale or ambiguous evidence fails closed.
- All host mutations pass through the GitHub Actuator.
- SAM may request auto-merge; GitHub branch protection remains authoritative.
- Requested, accepted, queued, cancelled and completed are distinct states.
- Dashboard, scripts and CLI are interface modes, not competing policy engines.
- Tests, contracts, SQL, deployment and reports support the one product.

## Migration gate

Route every interface through the Go application facade and canonical Gatehouse model. Remove duplicate policy/queue logic only after shared conformance vectors and reconciliation tests pass.

**Completion means:** one SAM program, one policy path and one auditable delivery ledger.
