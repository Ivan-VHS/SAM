# SAM — Gatehouse Policy-First Merge Control

**Signature feature:** one guarded, evidence-driven pull-request flow that decides eligibility, plans queue progression, requests GitHub auto-merge through a single actuator and reconciles the host's actual state.

## The recognizable delivery flow

**Observe → Normalize → Evaluate → Explain → Queue → Request Auto-Merge → Reconcile Host Result.**

SAM is not a generic GitHub dashboard or an immediate merge bot. It owns the policy decision and request path; GitHub remains the authority that enforces branch protection and completes the merge.

## The product's defining modules

- **Intake:** normalized PR, branch, checks, reviews and rules snapshot.
- **Merge Gate:** pure eligibility decision with stable reason codes.
- **Change Graph:** dependencies, affected components and impact.
- **Queue Planner:** deterministic ordering, conflicts and test planning.
- **GitHub Actuator:** sole production adapter permitted to request auto-merge.
- **Decision Receipt:** policy, evidence, requested action and observed result.
- **Conformance Corpus:** shared vectors for retained language adapters.

## Canonical implementation authority

- [System architecture](ARCHITECTURE.md) — control graph, policy and state semantics.
- [Merge gate contract](contracts/merge_gate.v1.json) — versioned eligibility policy.
- [Productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) and [Capability Forge](docs/CAPABILITY_FORGE_6448.md) — registered operator surfaces.

## Non-negotiable boundaries

- Missing, stale or ambiguous required review/check evidence fails closed.
- An accepted API request is not a completed merge.
- GitHub branch protection and required checks are never bypassed.
- One actuator owns side effects; CLI, Control Center and automation reuse it.
- Every repeatable write is idempotent and every decision has a receipt.

## Verification

Use `make fleet-audit` and `make test-ecosystem-audit`, plus the repository's current CI. Reconcile all state from GitHub; never infer success from a request response alone.
