# SAM — Portfolio Roadmap 2027

**Task:** 2027-01-01-portfolio-roadmap-auto-realization
**Role:** GitHub delivery control plane, review evidence, merge queue and remote reconciliation.

## Baseline
SAM provides policy, queue planning, audit receipts, guarded GitHub auto-merge and reconciliation. An accepted auto-merge request is not a merged PR. Missing or stale evidence fails closed.

## Stages
1. **P0 — Portfolio intake.** Normalize task IDs, repository matrix, ownership, target branch and base SHA. Gate: duplicate IDs, missing repos and unresolved ownership rejected.
2. **P1 — Evidence collection.** Collect current PR state, reviews, checks, commit SHA, changed paths and policy version. Gate: stale/head-mismatched evidence never passes.
3. **P2 — Decision receipts.** Store immutable, idempotent decisions with request ID, PR/head SHA, policy version, source evidence and outcome. Gate: replaying a request creates no duplicate side effect.
4. **P3 — Queue dependencies.** Plan merges from dependency/conflict graphs. Gate: conflict, changed head or missing check blocks promotion.
5. **P4 — Authorized actuator.** Request allowed actions only after reviews and checks; separate PR creation from merge. Gate: re-read remote state before reporting completion.
6. **P5 — Audit/operations.** Add bounded retries, rate-limit handling, recovery and exportable audit evidence. Gate: every action has revision-bound receipt.

## First slice
Verify receipt formats against current PR endpoints; add stale-head/check regression fixtures; exercise safe PR creation and reconciliation; preserve branch protection.

## Cross-repository boundaries
Reaper owns step policy and typed envelopes. Builder-UPT supplies build receipts and artifact hashes. Each repository supplies local task records and its own acceptance evidence.

## Completion
Never report a PR merged because an API request was accepted. Re-read the remote PR and exact head SHA first.