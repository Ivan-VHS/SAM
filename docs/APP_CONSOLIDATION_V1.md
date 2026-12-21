# SAM — application consolidation standard v1

**Status:** repository-specific integration contract and implementation gate. This file records the current application shape and defines how existing working parts become one coherent product without inventing backend parity.

## Product boundary

SAM is a polyglot safe auto-merge control plane. It must behave as one policy decision and one GitHub side-effect coordinator, not as a fleet of competing merge implementations.

Consolidation means one user journey, shared contracts and clear module ownership. It does not mean merging unrelated repositories, rewriting working subsystems, or creating a generic `utils` layer.

## Unified application model

- **Canonical policy:** Reaper `.rpr` defines eligibility, risk and merge authorization policy.
- **Adapter conformance:** Language-specific implementations are adapters over the same versioned policy constants and shared cases; none owns independent policy truth.
- **Queue planning:** Go/Rust/TypeScript components provide queue simulation, affected-graph analysis and scheduling without performing the final remote side effect.
- **Persistence:** SQL stores targets, attempts and idempotent receipts with auditable transitions.
- **GitHub effect adapter:** The allow-listed GitHub/Bash adapter requests auto-merge only; GitHub retains final authority under repository rules.
- **Operations UI/report:** One normalized per-PR decision and fleet report aggregates check, review, label and merge-queue evidence.

## Canonical user workflows

1. Load only repositories from the explicit allow-list and validate configuration.
2. Fetch PR, checks, reviews, unresolved threads, labels and current repository rules.
3. Evaluate the canonical Reaper policy; missing or ambiguous evidence fails closed.
4. Plan queue order and affected dependencies without invoking remote merge side effects.
5. Persist the attempt idempotently, then request GitHub auto-merge through the single approved adapter.
6. Reconcile the resulting GitHub state and publish an auditable decision record.

## Shared contracts

- Reaper policy is canonical; cross-language constants and fixtures are generated/pinned from the same versioned contract.
- Missing, pending, skipped, cancelled or ambiguous required checks never become approval.
- Human review requirements, blocking labels, draft state and explicit opt-in are evaluated centrally.
- Only one adapter may request GitHub auto-merge; no immediate merge, force-push, branch deletion or rule bypass.
- SQL attempt IDs and idempotency keys prevent duplicate requests and preserve retry/reconciliation history.

## Entry points

- `policy/merge_queue_policy.rpr` — canonical policy.
- `bash scripts/fleet_automerge.sh ...` — GitHub action adapter; dry-run is the default review path.
- `contracts/merge_gate.v1.json` — shared policy cases.
- `sql/merge_queue_schema.sql` — persistence contract.
- Per-language adapter tests via Make targets.

## State and lifecycle

A PR attempt moves through discovered → evaluated → queued → auto-merge-requested → reconciled or blocked. Each transition records source revision, evidence timestamps, policy version, idempotency key and adapter receipt. Retried identical requests must not duplicate side effects.

## Error and diagnostic contract

Normalize API/auth failure, missing data, pending status, policy rejection, stale head SHA, conflicting queue state, SQL failure and rate limit. Distinguish `blocked`, `retryable` and `unknown`; never retry an unknown side effect blindly.

## Security and side-effect boundary

Use an explicit repository allow-list. Never execute PR-provided text, scripts or shell fragments. Do not disable protections, force-push, bypass checks/labels or call immediate merge. Credentials stay in the host environment and are never copied into result records.

## Verification baseline

- `python -m reaper --check policy/merge_queue_policy.rpr`
- `DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json`
- Run Go/Rust/TypeScript/C#/PHP/SQL/Bash/Lua/Zig/Haskell/Erlang/Swift/Kotlin adapter tests available in the environment.
- Test missing checks, no approvals, open threads, draft PR, blocked label, stale SHA and duplicate attempt.
- Use a sandbox repository to verify request-auto-merge behavior without bypassing branch rules.

## Explicit non-goals and unqualified capabilities

- Immediate merge commands.
- Force-push or branch-protection mutation.
- Independent per-language policy decisions that drift from Reaper.
- Treating speculative queue plans as successful GitHub operations.

## Implementation sequence

1. Inventory every language adapter and mark production, compatibility, test-only or archival status.
2. Generate/pin adapter vectors from the canonical Reaper policy and require exact decision parity.
3. Centralize GitHub evidence normalization and policy evaluation before any side effect.
4. Route all remote write requests through one idempotent auto-merge coordinator.
5. Add reconciliation and retry tests for ambiguous API outcomes before fleet-wide rollout.

## Acceptance gate

The application is consolidated only when every advertised operation has one owner, one versioned request/result contract, deterministic error behavior, an explicit state/side-effect policy, tests at module and end-to-end workflow boundaries, and documentation tied to actual supported entry points. A manifest or architecture document alone is not evidence that a runtime feature has been implemented.
