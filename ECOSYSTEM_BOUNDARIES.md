# SAM — Ecosystem Boundary Contract

**Status:** portfolio governance policy, 2026-12-30. The current connected `Ivan-VHS` inventory contains 12 repositories. This document defines SAM's repository-governance role; it does not claim that every repository has enabled required checks or auto-merge.

## Product responsibility

SAM owns policy-first pull-request eligibility, dependency-aware queue planning, conformance evaluation, and the controlled request of GitHub's native auto-merge mechanism. It is a merge control plane, not a replacement for GitHub's merge engine, build systems, or branch protection.

## SAM owns

- Normalized snapshots of PR metadata, checks, reviews, repository rules, and relevant dependency evidence.
- A deterministic, explainable merge gate with stable reason codes.
- Change/dependency graphs and affected-test planning.
- Queue state, idempotency, leases, audit receipts, and policy simulation.
- The only authorized adapter that requests GitHub auto-merge under an approved policy.

## SAM does not own

- Product source code, build systems, or test results — each repository owns its implementation and CI.
- The authority to bypass required checks, reviews, branch rules, or repository protections.
- Immediate merge execution, force-pushing protected branches, or arbitrary build-command execution.
- Product-level architectural decisions — those belong to DAK, Reaper, Pytyliki, OPlague, VentuSample, Kaskad, Potreby, DIND, Noi, Kungen, and Builder-UPT.

## Ecosystem merge policy

A repository is eligible for an auto-merge request only when the observed PR snapshot is complete and fresh, required checks are successful, required reviews and repository rules are satisfied, the base/head relationship is understood, and no unresolved blocking conflict or policy violation remains.

Missing, stale, conflicting, or ambiguous evidence fails closed. A policy decision is a snapshot-bound result; a request to GitHub is not proof that the PR merged. SAM must observe and record the host's final result.

## Approved integration boundaries

| Peer / family | Permitted exchange | Ownership rule |
|---|---|---|
| All 12 visible repositories | PR metadata, check states, policy labels, dependency declarations and release evidence | Each product repository owns its code, build and CI evidence |
| DAK | OS/app manifests, platform capability declarations and release evidence | DAK owns kernel, native ABI, system services and Mora; SAM owns repository policy |
| Reaper | Canonical readable policy contracts, validation adapters and language conformance | Reaper owns language/compiler semantics; SAM owns operational merge policy |
| Pytyliki + OPlague | Bounded hardware/device evidence attached to change or release records | Each owns its domain data; inspection evidence does not authorize host mutation |
| DIND + Noi + VentuSample | Media-project, playback/review, audio-artifact and provenance references | DIND owns production state, Noi owns playback/look-development, VentuSample alone owns audio/DSP |
| Potreby + Kungen | Source-attributed motion or curriculum metadata where explicitly exchanged | Potreby owns game mechanics; Kungen owns authored curriculum and safety qualifications |
| Kaskad | Reproducible computational evidence and precision/provenance metadata | Kaskad owns its research claims; finite test results are not promoted to general proofs |
| Builder-UPT | Reviewed build-plan, execution and package receipts as evidence | Builder-UPT owns build planning/execution; SAM does not run arbitrary build commands |

## Build-system boundary

Builder-UPT is a distinct manifest-driven project builder and packager. It is not Build-Apt and must not be renamed or treated as a substitute. Build-Apt is the expected shared build system for the portfolio, but no Build-Apt repository was visible in the connected GitHub inventory during this pass. Its actual repository and interface must be reconciled before SAM or any project claims Build-Apt integration.

## Portfolio integration source of truth

- `PORTFOLIO_INTEGRATION_MAP.md` describes the functional consolidation families and the boundaries between products.
- `portfolio-integration-map.v1.json` is the machine-readable inventory and integration graph.
- Product-level contracts remain authoritative for their own schemas and implementation maturity.

## Mandatory safety invariants

1. Never replace review, required checks, branch protection, or rulesets.
2. Never issue an immediate merge command as an alternative to GitHub auto-merge.
3. Never treat a queued or requested auto-merge as a completed merge.
4. Bind each eligibility result to repository, PR number, base/head SHA, policy version, and evidence timestamp.
5. Use idempotency keys and concurrency controls to prevent duplicate or stale queue actions.
6. Re-evaluate eligibility when the PR head, base, checks, reviews, or repository rules change.
7. Keep an auditable decision receipt with reason codes and the observed GitHub outcome.

## Cross-repository change gates

A change to merge policy requires conformance fixtures, fail-closed tests, stale-snapshot tests, race/idempotency tests, and verification that the GitHub adapter cannot bypass host protections. Product repositories must keep owning and reporting their own test evidence.

## Change acceptance

A cross-project merge-policy change is ready only when the policy version is explicit, every adapter passes the shared conformance corpus, negative cases fail closed, the GitHub actuator requests only native auto-merge, and the observed host outcome is recorded separately from the request.
