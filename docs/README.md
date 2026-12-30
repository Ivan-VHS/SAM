# SAM documentation

## Controlled architecture

- [Controlled Implosion Standard v1](CONTROLLED_IMPLOSION_V1.md) — canonical merge-policy convergence and fail-closed adapter governance.

## Start here
- [GitHub Workbench](GITHUB_WORKBENCH.md) — six executable read-only modules for PRs, dependencies, repository archaeology, security, release planning and GitHub files.

- [Project README](../README.md) — policy, operating model, permissions and quick-start checks.
- [Merge Control Room Experience v1](MERGE_CONTROL_ROOM_EXPERIENCE_V1.md) — selected-PR focus, evidence-first eligibility, queue presentation and host-reconciliation states.
- [Unified Documentation and Semantics Standard](UNIFIED_DOCUMENTATION_STANDARD.md) — shared vocabulary and lossless consolidation policy.
- [Documentation Control](DOCUMENTATION_CONTROL.md) — SAM-specific policy, adapter, fail-closed and side-effect gates.
- [Compression and integrity standard](DOCUMENTATION_COMPRESSION_STANDARD.md) — lossless topic consolidation.
- [Polyglot Architecture](POLYGLOT_ARCHITECTURE.md) — authority, adapter roles and runtime boundaries.
- [Ecosystem Staged Delivery and Rollout v1](ECOSYSTEM_STAGED_DELIVERY_AND_ROLLOUT_V1.md) — automated commits, exact-SHA PR gates, producer-first integration, update rings and rollback.
- [Machine-readable rollout contract](../contracts/ecosystem_rollout.v1.json) and [schema](../contracts/ecosystem_rollout.v1.schema.json) — versioned policy enforced by `make validate-rollout` and `make test-rollout`.

## Canonical policy
- [MoonTreach legacy adoption](LEGACY_MOONTREACH_ADOPTION_V1.md) — historical graph-driven queue and CI-mediation concepts reconciled with SAM's current merge gate and speculative queue.

- [MoonTreach legacy adoption](LEGACY_MOONTREACH_ADOPTION_V1.md) — historical graph-driven queue and CI-mediation concepts reconciled with SAM's current merge gate and speculative queue.
- [Reaper policy contract](../policy/merge_queue_policy.rpr) — canonical human-readable merge-gate rules.
- [Machine-readable merge gate](../contracts/merge_gate.v1.json) — versioned cross-language requirements.

## Verification and operations

- [Repository workflows](../.github/workflows/) — CI and conformance runners.
- [Makefile](../Makefile) — local toolchain targets and test commands.
- [Fleet auto-merge adapter](../scripts/fleet_automerge.sh) — the only remote GitHub auto-merge request path.

## Repository structure

- [Repository structure profile](REPOSITORY_STRUCTURE_PROFILE.md) — canonical directory map, ownership boundaries and safe migration rules.
- [Unified repository structure standard](https://github.com/Ivan-VHS/DAK/blob/main/docs/REPOSITORY_STRUCTURE_STANDARD.md) — shared rules for files, branches, history and CI.

## Repository reorganization

- [Repository-specific reorganization plan](REPOSITORY_REORGANIZATION_PLAN.md) — concrete migration priorities, canonical paths, safety boundaries and acceptance checks.
