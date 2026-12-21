# Legacy adoption — MoonTreach into SAM

## Canonical ownership

The earlier **MoonTreach** concept described a CI/CD acceleration and merge-mediation engine with graph-driven queues and predictive test-impact analysis. Its merge-eligibility, speculative queue and repository-side automation responsibilities now belong to **SAM**. Do not recreate MoonTreach as a second merge controller.

SAM's current authoritative policy is:
- `policy/merge_queue_policy.rpr` — readable policy source;
- `contracts/merge_gate.v1.json` — versioned cross-language contract;
- `src/ts/merge-gate.ts` — deterministic eligibility gate;
- `src/ts/speculative-queue.ts` — deterministic prefix-build/speculative slot planning;
- `src/go/`, `src/rust/`, `src/csharp/` and other adapters — language-specific conformance surfaces;
- `scripts/fleet_automerge.sh` — the sole remote GitHub auto-merge request path;
- `sql/merge_queue_schema.sql` — durable target and attempt records.

## Adaptation of the old concept

| MoonTreach idea | SAM owner | Current evidence and maturity |
|---|---|---|
| Merge eligibility | Canonical merge gate | Implemented policy/adapter tests; fail-closed checks for approvals, CI, resolved threads, opt-in and blocking labels. |
| Graph-driven merge queue | Speculative queue and affected-graph planning | `buildSpeculativeSlots` creates deterministic prefix plans. It does not itself execute builds or merge PRs. |
| CI acceleration | Speculative prefix build planning | Queue planning is implemented as a deterministic plan model; CI execution remains provider/workflow-owned. |
| Predictive test impact | Affected-graph analysis backlog | Preserve as a distinct research/implementation gate until source, dependency graph contract and false-negative tests are evidenced. Do not claim test selection or prediction is shipped merely because a queue planner exists. |
| Merge mediation | Fleet GitHub adapter | Requests GitHub auto-merge only; it does not issue immediate merge commands or alter branch protection. |

## Safety and operational rules

- No direct `gh pr merge` path; only `gh pr merge --auto` after policy approval.
- Missing checks, review state, approvals, labels or provider data fail closed.
- No force-push, branch protection changes, bypass labels or unreviewed queue insertion.
- Human approval and repository rules remain authoritative.
- Speculative plan IDs are not Git object IDs and must never be sent to Git as commit hashes.

## Portfolio boundary

DAK/Mora may present a SAM operator surface. Reaper may provide the readable policy language. SAM owns queue planning and merge eligibility. The old MoonTreach name is retained only as historical lineage; SAM is the active product.
