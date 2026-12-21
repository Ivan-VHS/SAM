# SAM — Gatehouse Merge Assurance Atlas 2026

> **Status:** design/content proposal dated 2026-12-13. This document does not claim the proposed capabilities are already implemented or released.

![SAM — Gatehouse Merge Assurance Atlas 2026](EVOLUTION_ATLAS_2026-12-13.svg)

## Purpose and decision

SAM remains a policy-first merge control plane. Strengthen the observable lifecycle around one safe actuator while keeping all language adapters conformant to one versioned policy contract.

**Design thesis:** A merge request is not a merge; preserve evidence and reconcile the host outcome.

## Proposed capability package

### 1. Evidence Snapshot and Freshness

Capture PR state, target/head SHAs, checks, approvals, unresolved threads, labels, branch protection and ruleset evidence with observation timestamps.

**Acceptance direction:** Missing, stale or ambiguous evidence fails closed with a reason code; a successful API read is not assumed current forever.

### 2. Pure Merge Gate

Make eligibility a deterministic function of a snapshot and policy version. Return `eligible`, `blocked`, `pending` or `unknown` plus ordered reason codes and evidence references.

**Acceptance direction:** The pure gate has no network side effects and can be replayed from a stored receipt.

### 3. Queue Planner and Lease Model

Use idempotency keys and expiring worker leases to prevent duplicate processing. Model dependency edges, conflict predictions, fairness and starvation prevention separately from merge eligibility.

**Acceptance direction:** Predicted conflicts are warnings, not guarantees. Queue priority never overrides policy.

### 4. GitHub Actuator and Reconciliation

Keep one production adapter that requests GitHub auto-merge. Never issue an immediate merge command or weaken branch protection. Re-read host state after request and record accepted, queued, cancelled, merged or unknown outcomes.

**Acceptance direction:** Timeouts and partial responses become `unknown/pending`, never fabricated success.

### 5. Polyglot Conformance Corpus

Keep one normative `merge_gate.v1` contract and shared test vectors. Retain only language adapters with a real consumer or clear conformance value; keep esoteric-language examples out of production control paths.

**Acceptance direction:** Every retained adapter must produce the same eligibility and reason codes for the same snapshot.

## Versioned contracts to define

- `merge-gate.v1` defines required evidence, policy version, status and stable reason codes.
- `pr-snapshot.v1` includes head/base SHA, checks, reviews, threads, labels and ruleset observation time.
- `queue-lease.v1` includes worker, expiry, idempotency key and retry count.
- `merge-request-receipt.v1` records exact auto-merge request and host response.
- `host-reconciliation.v1` records observed final state and separates request acceptance from completed merge.

## Verification and quality gates

1. Golden conformance vectors across retained language implementations.
2. Fail-closed tests for absent, stale, cancelled, skipped and ambiguous checks.
3. Review-thread and approval edge cases, including changed-head invalidation.
4. Retry and lease-expiry tests proving no duplicate auto-merge request.
5. Rate-limit, timeout and partial-response tests producing unknown/pending state.
6. Ruleset tests proving policy never weakens host requirements.
7. Reconciliation tests for queued, disabled, cancelled and completed outcomes.

## Non-negotiable boundaries

- SAM requests auto-merge; GitHub performs the actual protected merge.
- No direct merge-now action and no automatic weakening of repository protections.
- The production path has one network actuator; language mirrors are not competing controllers.

**Cross-repository ownership:** GitHub owns the actual protected merge and CI execution. Reaper owns language semantics. SAM owns PR eligibility, queue planning and auto-merge requests.

## Visual and product surfaces

The companion SVG is an architectural map for documentation, release notes and review discussion. It is deliberately labeled as a proposal. Before publishing product screenshots or feature claims, replace conceptual elements with captures from a verified build. Keep diagrams accessible, version-controlled and consistent with source contracts.

Recommended follow-on visual set:
- component map showing ownership and data flow;
- state-machine view for the primary lifecycle;
- diagnostic/evidence example with realistic values;
- storyboard for the main desktop/CLI workflow;
- verification map showing which claims are actually covered.

## Delivery sequence

1. Freeze merge-gate/snapshot schemas and add replayable reason-coded receipts.
2. Harden queue leases and the single auto-merge actuator.
3. Add reconciliation, fairness and cross-language conformance gates.

## Release readiness checklist

- [ ] Each proposed feature has an owner and bounded acceptance criterion.
- [ ] Existing canonical contracts and project terminology are reused where possible.
- [ ] No unsupported capability is described as shipped, stable or production-ready.
- [ ] Negative tests cover missing, stale, malformed and ambiguous inputs.
- [ ] The diagram matches the implementation boundary and has accessible text.
- [ ] CI, independent review, rights/licensing and release evidence are checked before public release.
- [ ] The default branch remains unchanged until review and required checks pass.

## Change policy

This atlas is additive. It does not silently replace existing architecture, licenses, API contracts, release workflows or safety policy. If an existing normative document conflicts with a proposal here, resolve the conflict explicitly and update the canonical source first.

---
*Prepared for the SAM repository by the Ivan-VHS ecosystem content pass.*
