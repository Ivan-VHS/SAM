> **Authority:** This is a subordinate protocol specification for contract exchange and evidence receipts, not an independent rollout roadmap. Portfolio priority and delivery status are controlled by SAM-001 through SAM-005 in the [sovereign roadmap](../../../SOVEREIGN-ROADMAP.md). Its own text explicitly requires runtime adapters to be treated as unshipped until implemented and reviewed.

# SAM — NextGen Ecosystem Contract and Receipt Specification

**Repository:** Ivan-VHS/SAM  
**Domain:** Policy-first pull-request eligibility, merge queue planning and GitHub auto-merge actuation  
**Release train:** nextgen-2026.12

## Step 1 — Foundation and contract hardening

Normalize intake into a deterministic evidence snapshot: PR state, draft status, title policy, reviews, required checks, ruleset state, head SHA freshness and conflict evidence. Publish stable reason codes and a canonical policy-vector corpus for every supported language adapter.

Deliverables: immutable project identity; provided/consumed contract IDs; canonical exchange envelope; domain receipt; standard-library validator; negative tests; isolated CI gate.

## Step 2 — Domain adapters and integration readiness

Harden dependency-aware queue planning, speculative test impact and actuator receipts. Add idempotency keys, concurrency-safe queue state, stale-evidence rejection and post-request host verification. Explicitly distinguish eligible, request accepted and merge completed.

Exit gate: consumer-side schema validation, source provenance, least-privilege boundaries and reproducible fixtures must exist before runtime adapters are enabled. This overlay prepares contracts; it does not claim a runtime adapter is shipped.

## Non-negotiable boundaries

One canonical readable policy remains authoritative. Only the GitHub actuator may request host auto-merge. Never bypass required reviews, CI checks or repository rules. Queue decisions are advisory until the host confirms the resulting state.

## Definition of done

- Stable project and capability identifiers.
- Emitted artifacts use declared provided contracts.
- Consumed contracts are version-pinned and validated.
- Negative tests reject foreign producers, undeclared contracts and payload tampering.
- CI validates this additive layer and does not replace native project CI.
- Existing behavior remains unchanged until a separately reviewed implementation PR adds runtime adapters.
