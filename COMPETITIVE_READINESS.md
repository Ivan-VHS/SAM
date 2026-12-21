# SAM — Competitive Readiness and Production Qualification

**Baseline:** 2026-12-15. SAM is treated as a policy-first merge control-plane prototype until authenticated, durable and observable end-to-end operation is proven.

## Product promise

SAM/Gatehouse should produce an explainable eligibility decision from a captured pull-request snapshot and a versioned policy, plan safe queue operations, request host auto-merge only when every gate passes, and observe the host's final result. The Git hosting provider remains authoritative for checks, protections and merge outcome.

## Current documented scope

The repository describes a canonical Reaper policy contract, independently tested language adapters, queue/planning primitives and a GitHub/Bash adapter that requests auto-merge rather than issuing an immediate merge. The documented Go command is a deterministic policy prototype, not a production GitHub controller or a full dashboard. Current SAM repository settings documented in the README note that main is not protected and the active ruleset has no rules; release readiness must not assume repository protection is enabled.

## P0 — Preserve fail-closed correctness

- Capture PR state, head SHA, base SHA, check runs, reviews, review threads, labels, draft status, ruleset/policy version and observation timestamps.
- Reject missing, stale, incomplete, cancelled, skipped, pending or ambiguous evidence.
- Bind the decision receipt to the exact snapshot and policy version; do not reuse a decision after the head SHA changes.
- Require explicit human approval and resolved review threads according to policy.
- Request auto-merge only; never call an immediate merge endpoint and never weaken branch protection or required checks.
- Poll/observe the provider result and distinguish request accepted, waiting, merged, rejected and unknown.

**Acceptance:** fixtures cover stale head SHA, absent checks, failed/cancelled checks, missing reviews, unresolved threads, blocking labels, draft PRs, rate limits and provider errors. Every rejection contains a stable reason code.

## P0 — Make repository safety visible

Document and test repository protections separately from SAM policy. SAM must not silently make an unprotected branch safe. Require an explicit protection/ruleset preflight and show missing required rules as a blocking finding. Any policy permitting force-push must be separately reviewed; auto-merge does not require force-push.

## P1 — Build durable operations

- Add authenticated, least-privilege provider adapters and webhook signature verification.
- Persist queue state with idempotency keys, leases, retry budgets and crash recovery.
- Handle pagination, API rate limits, webhook duplication and out-of-order delivery.
- Make dry-run the default for new integrations.
- Provide audit export with actor, observation time, decision reasons, PR snapshot and host response.
- Add dependency/test-impact planning only as advisory until it is validated against real CI outcomes.

## P1 — Prove fleet operation

Run controlled end-to-end tests against disposable repositories with known rulesets and workflows. Measure decision correctness against expected fixtures, duplicate-request prevention and recovery after controller restart. Keep customer repositories out of destructive integration tests.

## Release gate

- [ ] Policy decisions are pure, deterministic and versioned.
- [ ] Missing/stale/ambiguous evidence fails closed.
- [ ] Snapshot/head SHA is revalidated before auto-merge request.
- [ ] Authenticated provider calls are least-privilege and auditable.
- [ ] Auto-merge request and final merge outcome are distinct states.
- [ ] Repository protection gaps block or warn explicitly.
- [ ] Persistent queue, idempotency and recovery tests pass.
- [ ] Controlled end-to-end test passes on a disposable repository.

## Metrics

Track false-allow and false-block rates on labelled fixtures, stale-snapshot rejection, duplicate request count, queue recovery success, provider rate-limit handling, time from request to observed outcome and audit receipt completeness. Never report an auto-merge request as a completed merge.
