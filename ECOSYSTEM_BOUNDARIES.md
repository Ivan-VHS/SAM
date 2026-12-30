# SAM — Ecosystem Boundary Contract

**Status:** architectural boundary policy, 2026-12-16. This document defines SAM's repository-governance role; it does not claim that every repository has already enabled the required checks or auto-merge settings.

## Product responsibility

SAM owns policy-first pull-request eligibility, dependency-aware queue planning, conformance evaluation, and the controlled request of GitHub's native auto-merge mechanism. It is a merge control plane, not a replacement for GitHub's merge engine or branch protection.

## SAM owns

- Normalized snapshots of PR metadata, checks, reviews, repository rules, and relevant dependency evidence.
- A deterministic, explainable merge gate with stable reason codes.
- Change/dependency graphs and affected-test planning.
- Queue state, idempotency, leases, audit receipts, and policy simulation.
- The only authorized adapter that requests GitHub auto-merge under an approved policy.

## SAM does not own

- Product source code, build systems, or test results — each repository owns its own implementation and CI.
- The authority to bypass required checks, reviews, branch rules, or repository protections.
- Immediate merge execution or force-pushing protected branches.
- Product-level architectural decisions — those belong to the owners of Reaper, DAK, Pytyliki, OPlague, VentuSample, MEMENTO, Ynifed, Kaskad, and Kungen.

## Ecosystem merge policy

A repository is eligible for an auto-merge request only when the observed PR snapshot is complete and fresh, required checks are successful, required reviews and repository rules are satisfied, the base/head relationship is understood, and no unresolved blocking conflict or policy violation remains.

Missing, stale, conflicting, or ambiguous evidence fails closed. A policy decision is a snapshot-bound result; a request to GitHub is not proof that the PR merged. SAM must observe and record the host's final result.

## Approved integration boundaries

| Peer | Permitted exchange | Ownership rule |
|---|---|---|
| All project repositories | PR metadata, check states, policy labels, dependency declarations, and release evidence | The project repository owns code and CI evidence |
| Reaper | Canonical readable policy contract and reason-code semantics where adopted | Reaper owns language semantics; SAM owns operational merge policy |
| Ynifed | Links to decision/evidence records supporting a change | Ynifed owns decision records; SAM owns the merge receipt |
| MEMENTO | Optional follow-up task references after a merge decision | MEMENTO owns the task lifecycle |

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
