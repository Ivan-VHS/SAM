# SAM — Unified Master Roadmap 2027

**Document ID:** SAM-MASTER-ROADMAP/2.0.0  
**Role:** GitHub delivery control plane, PR eligibility, merge-queue planning, guarded auto-merge requests and remote reconciliation.

## 0. Authority and state model

This is the sole combined SAM roadmap. SAM owns portfolio intake, captured PR evidence, pure eligibility decisions, queue plans, idempotent receipts, one GitHub actuator and remote reconciliation. GitHub remains the authority that actually merges; CI providers own checks; Reaper owns language semantics and cross-project task policy.

One canonical policy and one production remote-effect path. The merge gate is a pure function over a captured evidence snapshot and versioned merge_gate.v1 contract. Missing, stale, ambiguous or head-mismatched evidence fails closed. An accepted auto-merge request is not a merge. Timeout or missing remote state remains unknown/pending, never success.

## 1. Canonical delivery lifecycle

Observe → Normalize → Evaluate → Explain → Queue → Request Auto-Merge → Reconcile Host Result.

| Component | Owner | Required behavior |
|---|---|---|
| Intake | SAM | Normalize PR, repo, branch, base/head SHA, draft, changed paths, checks, reviews and ruleset evidence |
| Merge Gate | SAM policy | Pure eligibility decision with stable reason codes; unknown/stale evidence denied |
| Change Graph | SAM | Dependency/conflict/impact relation and affected component evidence |
| Queue Planner | SAM | Dependency-aware ordering, lease, stale-state and conflict prediction |
| GitHub Actuator | Single production adapter | Request GitHub auto-merge only; never bypass protection or immediate merge |
| Decision Receipt | SAM | Immutable policy/evidence/action/host-result record, idempotent by request identity |
| Conformance Corpus | SAM/Reaper adapters | Same vectors must produce same policy decisions in every retained adapter |

## 2. Roadmap P0–P7

**P0 Portfolio intake:** current 13-repository registry, task IDs, owner profiles and branch policy. Gate: duplicate/missing repositories, stale IDs and unresolved ownership rejected.

**P1 Fresh evidence:** collect PR state, exact head SHA, checks, reviews, approvals, unresolved threads, rulesets and changed paths. Gate: stale/mismatched/unknown evidence cannot pass.

**P2 Decision receipts:** immutable/idempotent receipts with request ID, PR/head SHA, policy version, input evidence and outcome. Gate: duplicate request has no duplicate side effect; replay is deterministic.

**P3 Queue planning:** dependency/conflict graph, leases, concurrency policy, cancellation, stale lease and branch conflict detection. Gate: updated head invalidates downstream eligibility.

**P4 Authorized actuator:** auto-merge request only after required checks, review and policy gates. Re-read remote state before reporting. Gate: idempotent API action and host-state reconciliation.

**P5 Fleet reconciliation:** compare Reaper portfolio map, SAM fleet registry and repo-local .portfolio/task.json records. Gate: exact alignment and one work package per repository.

**P6 Operational hardening:** bounded retries, rate limits, recovery, audit export, secret redaction and observability. Gate: deterministic failure/unknown behavior and secure receipts.

**P7 Release:** signed/provenance artifacts for SAM itself, clean install/build, migration and protected release workflow. Gate: exact revision, approvals and post-release remote checks.

## 3. OmniRepo full-portfolio participation

OmniRepo treats every task as a 13-repository task. Reaper creates one project-native work package per repository; SAM validates fleet alignment and is the only GitHub issue-dispatch actuator. Each repository implements its native contribution, local manifest, validator, completion receipt and CI evidence. A package must produce a real local artifact or integration/verification contribution; empty commits and token-only changes are prohibited.

Default dispatch mode is dry-run. Apply mode requires scoped Issues read/write token, same-repo task identity, duplicate marker check and per-repo task_dispatch_enabled. Task participation and auto-merge qualification are separate flags. Adapt each deliverable to its actual domain; do not silently skip repositories.

## 4. Unified Portfolio Capability Fabric

Product families preserve distinct owners: hardware workbench (Pytyliki processor evidence, OPlague device/driver evidence); creative media (DIND production state, Noi review/look, VentuSample all audio/DSP, Reaper orchestration); engineering/delivery (Reaper language, Builder-UPT build, SAM repo delivery, DAK OS); combat/instruction (Potreby game, Kungen curriculum); mathematical research (Kaskad definitions/proofs).

One canonical owner per capability. Publish versioned producer and consumer contracts; pin immutable source/artifact revisions; test positive, negative, boundary and compatibility on both sides. Registry entries or PR descriptions do not make an adapter operational.

## 5. Architecture and integration boundaries

- Reaper owns policy and typed step envelopes; SAM owns remote GitHub dispatch and PR reconciliation. Reaper is not another GitHub actuator.
- Builder-UPT builds/tests/packages locally and produces artifact receipts; SAM consumes receipts and requests GitHub operations.
- Each repository owns its native source, build, tests and product data. SAM does not copy peer source trees or own their implementation.
- DAK owns OS/session and privileged device lifecycle; OPlague remains read-only evidence. VentuSample remains the sole audio owner.
- Branch protections, required reviews, required checks and repository rules are never weakened to satisfy automation.

## 6. Capability/action catalogs

The repository contains large productivity/action and capability catalogs, including 133 productivity actions and a 6448-capability inventory. They are catalogues, not proof that every action is implemented. Every executable operation requires real owner, permission, schema, resource bound, test and receipt. No arbitrary shell/script execution or hidden host effect is introduced by a catalogue row.

## 7. Reorganization and language adapters

Retain one canonical merge policy source (policy/merge_queue_policy.rpr), machine-readable contracts/merge_gate.v1.json, command/orchestration modules and one remote-effect adapter. C++, Go, Rust, TypeScript, Lua and Reaper layers are policy adapters/conformance clients; none may fork authoritative eligibility state. Remove duplicates only after shared valid/invalid vectors, fail-closed tests, idempotent retries and remote receipts pass.

## 8. Candidate verification

    python tools/omni_repo.py validate
    python tools/omni_repo.py plan --title TITLE --summary SUMMARY --acceptance CRITERION --output omni_repo_task_plan.json
    python tools/omni_repo_dispatch.py --plan omni_repo_task_plan.json
    python -m unittest discover -s tests
    make test-portfolio-fabric
    make fleet-audit

These are source-derived candidate commands. Exact target and current test names must be verified on the current head. A passing local gate is not proof that GitHub merged a PR.

## 9. Source register

- docs/ARCHITECTURE.md — Gatehouse domain graph, pure policy, queue and remote authority.
- docs/OMNI_REPO_TASK_DISPATCH.md — 13-repo work package, dry-run and evidence flow.
- docs/REPOSITORY_REORGANIZATION_PLAN.md — canonical merge policy, one remote side-effect adapter and language adapters.
- docs/UNIFIED_PORTFOLIO_CAPABILITY_FABRIC.md — owner families, contracts and integration evidence rules.
- docs/nextgen-rollout-2026-12-19/nextgen/ROADMAP.md — contract hardening and integration readiness.
- docs/PORTFOLIO_ROADMAP_2027.md — previous portfolio summary, now compatibility index.
- contracts/merge_gate.v1.json and policy/merge_queue_policy.rpr — normative contract/policy.
- README.md, templates, CI workflows and tests — usage, guardrails and executable acceptance.

## 10. Maintenance

Every decision records snapshot, policy version, exact SHA, action and reconciled host outcome. An accepted auto-merge request is not reported as a merge until GitHub says merged. No force-push, immediate merge, branch-protection bypass, direct main write or secret-bearing receipt.

## 11. Complete legacy planning-source inventory

The following source paths were present in this repository tree when this master was rebuilt. Their requirements, decisions, lists, acceptance constraints and historical context are integrated in the master sections above. The files remain available as subordinate technical sources and provenance; their original status words are not implementation evidence. When a source changes, reconcile both the affected master requirement and this inventory.

- docs/ARCHITECTURE.md
- docs/CAPABILITY_FORGE_6448.md
- docs/EVOLUTION_ATLAS_2026-12-13.md
- docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md
- docs/OMNI_REPO_TASK_DISPATCH.md
- docs/POLYGLOT_ARCHITECTURE.md
- docs/POLYGLOT_FABRIC.md
- docs/PROJECT_ATLAS.md
- docs/REAPER_FIRST_ARCHITECTURE_V1.md
- docs/RELEASE_TRUST.md
- docs/RELEASE_TRUST_2.md
- docs/REORG_PLAN.md
- docs/REPOSITORY_REORGANIZATION_PLAN.md
- docs/REPOSITORY_TREE_IMPLEMENTATION_GUIDE_RU.md
- docs/UNIFIED_PORTFOLIO_CAPABILITY_FABRIC.md
- docs/VISUAL_HELP_ATLAS.md
- docs/architecture/CORE_FUNCTION_ARCHITECTURE.md
- docs/architecture/PORTFOLIO_FUNCTION_COMPRESSION_INDEX.md
- docs/audits/100-200-point-plan-audit-2026-12-25.md
- docs/design-system/VISUAL_QUALITY_STANDARD_V2.md
- docs/design-system/ivan-vhs-project-profile.v1.json
- docs/engineering/CHANGE_PLAN_IMPLEMENTATION_V1.md
- docs/engineering/HYR_RUNTIME_V2_RELEASE_GATE.md
- docs/governance/PORTFOLIO_REPOSITORY_REGISTER.v1.json
- docs/governance/REPOSITORY_RECORDS_AND_ACCOUNTING.md
- docs/handbook/ARCHITECTURE_MAP.md
- docs/handbook/QUALITY_AND_COMPLETION.md
- docs/nextgen-rollout-2026-12-19/nextgen/CROSS_REPOSITORY_CONTRACTS.md
- docs/nextgen-rollout-2026-12-19/nextgen/ROADMAP.md
- docs/nextgen-rollout-2026-12-19/tests/test_ecosystem_contracts.rpr
- docs/nextgen-rollout-2026-12-19/tools/verify_ecosystem_contracts.rpr
- docs/project-atlas/atlas.json
- docs/standards/ENGINEERING_AND_RELEASE_200.md
- docs/uiux/SAM_CONSOLE_VISUAL_CONTRACT_2027.md
- docs/visual-atlas/IDENTITY.md
