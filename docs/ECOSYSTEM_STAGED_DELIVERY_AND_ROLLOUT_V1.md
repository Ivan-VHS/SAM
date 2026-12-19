# Ecosystem staged delivery, commits and rollout v1

**Contract:** `sam.ecosystem-rollout.v1`  
**Policy owner:** SAM  
**Fleet source of truth:** `.github/federation-repos.json`  
**Default branch:** `main`  
**Status:** normative control-plane policy; every repository and deployment target must separately adopt and verify its local gates

## 1. Purpose

SAM coordinates safe, dependency-ordered work across the Ivan-VHS repository fleet. It does not own the application source code, kernel, compiler, audio engine, research claims or release signing keys of its peers. Each repository remains authoritative for its own implementation, test suite, release artifacts and permissions.

This document formalizes the existing merge-gate and automation model into one staged protocol for:
- automated task intake and patch proposals;
- feature branches and small, traceable commits;
- exact-SHA CI and review;
- producer-first cross-repository contract rollout;
- canary, limited, broad and stable update rings;
- release qualification, staged installation and rollback;
- durable receipts and fleet status.

The machine-readable policy is [`contracts/ecosystem_rollout.v1.json`](../contracts/ecosystem_rollout.v1.json), validated by [its schema](../contracts/ecosystem_rollout.v1.schema.json) and [the executable validator](../tools/validate_ecosystem_rollout.py).

## 2. Authority and repository map

The fleet is discovered only from `.github/federation-repos.json`. That file currently contains ten enabled repositories on `main`: DAK, Reaper, Pytyliki, OPlague, VentuSample, Kaskad, Ynifed, MEMENTO, SAM and Kungen. Do not maintain a second manually edited allow-list in an agent prompt or workflow.

SAM owns policy evaluation and the one GitHub-side auto-merge request adapter. Reaper remains the canonical readable policy; language-specific SAM adapters are conformance implementations, not competing controllers.

Repository domain ownership is fixed by the Duck ecosystem blueprint:
- DAK owns Duck OS, kernel integration, Mora and game-runtime contracts.
- Reaper owns language semantics, compiler, IR and declarative policy.
- Pytyliki owns processor inspection, bounded native measurement and explicitly assigned native hardware mechanisms.
- OPlague owns read-only device/package inspection.
- VentuSample exclusively owns audio and DSP.
- Kaskad owns mathematical definitions, proof status and computational research records.
- Ynifed owns its decision archive, YNI and .ynq domains and Nexus application/query boundary.
- MEMENTO owns RIFT state, projections and recovery.
- SAM owns merge eligibility, queue planning and fleet GitHub requests.
- Kungen owns its independent karate handbook and learning product.

Fleet membership is not runtime coupling. A repository can be a SAM governance target without being a Duck OS component.

## 3. Task envelope and automated commits

Every automated change begins as a bounded task envelope:

```text
Task = (
  task_id, repository, base_sha, scope, constraints,
  acceptance_tests, dependencies, risk, budget
)
```

The task envelope is immutable for one proposal cycle. A proposal must report its exact base SHA, allowed changed paths, commit list, public API/schema/ABI impact, dependency and license changes, commands actually executed, raw test outcomes, unresolved risks and required human decisions.

### 3.1 Commit rules

1. Read the target repository and record its default branch HEAD SHA.
2. Create a scoped feature branch from that exact base; one repository and one concern per branch.
3. Commit in reviewable increments with Conventional Commit subject lines and a task/PR reference in the body.
4. Keep generated artifacts, build directories, caches, local credentials and secrets out of source commits.
5. Rebase or recreate stale proposals only after re-reading the new base and re-running the complete relevant gate.
6. Never write automated commits directly to `main`, force-push, rewrite tags or delete a branch to conceal a failed run.
7. Open a PR with an acceptance checklist, scope, test evidence, migration/rollback note and dependency links.
8. Run CI against the PR head SHA and record that SHA in the receipt. If the head changes, prior head-specific green evidence is stale.

SAM may read fleet state, create a branch/commit/PR when authorized, evaluate gates and request auto-merge. It may not bypass checks/reviews, modify repository rulesets, use force-push, publish releases or deploy to machines as a side effect of queue admission.

### 3.2 Independent evidence

Agent-authored claims are proposals, not test evidence. A gate is green only when GitHub reports the required check on the exact PR head as successful and the repository's own policy is satisfied. Missing, pending, failed, cancelled, skipped-required or ambiguous checks fail closed. A green check from a different commit does not qualify.

Kernel, boot, privilege, security, ABI, compiler semantics, IR, serialized formats, mathematical proof status, signing, release and workflow-permission changes require human review even when automated tests pass.

## 4. Pull-request admission and merge request

A PR is eligible only when all of these are true:
- repository is enabled in the SAM fleet allow-list;
- base branch is the declared branch (normally `main`);
- PR is open, ready for review and not a draft;
- title follows the repository's Conventional Commit policy;
- required checks exist and all required checks succeed on the exact head SHA;
- minimum human approval is present (at least one by default);
- review threads are resolved;
- no blocking label is present;
- dependencies are merged or explicitly satisfied;
- the PR is within its declared scope and passes independent policy validation.

The SAM adapter requests GitHub auto-merge with the repository-approved merge method. GitHub's own branch protection/rulesets remain the final enforcement layer. An auto-merge request is not an immediate merge and is not evidence that the PR eventually merged.

**Remote configuration must be observed, not inferred.** A checked-in ruleset template or local JSON policy does not prove that GitHub has applied the rule. Periodically audit each repo's branch protection, active rulesets, required checks, review settings, force-push and deletion restrictions. The last recorded SAM README observation reported that SAM's own `main` was unprotected and its active ruleset had no rules; verify the live setting before treating the control plane itself as protected.

## 5. Cross-repository integration order

When one capability crosses repositories, do not open a simultaneous fleet-wide rewrite. Use this order:

1. **Contract owner:** publish a backwards-compatible schema/ABI/IR contract and positive, negative, boundary and unknown/null fixtures.
2. **Producer:** implement and test the exported capability; release or pin its exact commit/artifact.
3. **Consumer:** update one consumer adapter at a time to the pinned producer contract.
4. **Conformance:** run producer and consumer tests against the same schema version and recorded SHAs.
5. **Fleet adoption:** update the shared compatibility matrix and only then proceed to the next consumer.
6. **Retirement:** remove a legacy path only after no enabled consumer depends on it and rollback evidence exists.

Cross-repository changes use an explicit compatibility window: consumers accept the current and next compatible contract during migration where feasible; producers do not silently break the current version. Breaking changes require a new major contract version and an announced migration plan.

No peer imports another repository's private source tree as a substitute for a public contract. Pin source commits and dependency artifacts immutably. Reuse existing peer contracts; do not create a second policy or runtime that duplicates the owning repository's domain.

## 6. Staged release and update rings

Code integration and end-user rollout are separate state machines. A merged PR does not automatically mean that a release is published or installed.

| Ring | Target | Required evidence before promotion |
|---|---|---|
| **Canary** | CI, maintainers and explicitly selected test machines | Exact artifact digest; clean install/upgrade; boot/service health; smoke tests; logs and recovery receipt |
| **Limited** | Small opt-in cohort | Canary stable for the declared observation window; no critical regressions; compatibility and data migrations validated |
| **Broad** | General opted-in cohort | Limited cohort meets health/error thresholds; rollback rehearsed; support/recovery path available |
| **Stable** | Default supported channel | Release signed/verified where required; compatibility matrix updated; documentation and artifact provenance complete |

A cohort advances only after the declared checks pass. The rollout record includes product/version, source commit, artifact digest, target platform, cohort, start/end observation, health summary, migration receipt, decision and operator/automation identity.

### 6.1 Update transaction

Each install/update is a transaction:
1. verify publisher/signature and artifact digest;
2. validate target, version, dependency and available storage;
3. snapshot the last known-good application/system image and user-data migration state as appropriate;
4. stage the new artifact without replacing the active version;
5. validate package/file integrity and compatibility;
6. activate through the platform's supported boot-slot or package switch;
7. run boot, service readiness, launch and data-health checks;
8. commit the new active version and append a receipt.

If any critical check fails, stop the cohort and restore the previous known-good artifact. Do not silently roll back user data. Data format changes must use expand/migrate/contract, dual-read or a tested restore procedure. If a safe restore cannot be proven, leave the system in a recoverable maintenance state and require operator action.

### 6.2 Stop/rollback conditions

Stop promotion on any of:
- invalid signature, artifact digest or source provenance;
- boot failure or failure of a critical system service to become ready;
- repeated application/service crash or restart threshold breach;
- ABI/schema incompatibility or data-integrity failure;
- device/driver regression, resource exhaustion or unbounded queue/backpressure;
- loss of required telemetry or inability to confirm update completion.

An unknown health result is not a pass. A rollback is itself tested, versioned and recorded; it must not overwrite evidence of the failed attempt.

## 7. Uptime, service health and fleet status

A reliable status snapshot separates:
- repository/PR state;
- exact-SHA CI state;
- build artifact state;
- release publication state;
- install/update cohort state;
- boot uptime and service-ready uptime on a target;
- user-visible availability and degraded/unknown intervals.

Uptime uses a monotonic clock within a boot epoch. Wall-clock time is for display/correlation and must not be used as a duration source. Every record carries repository, commit, workflow run, target, boot/update epoch, sequence and observation time. A missing status is `unknown`, never green.

The fleet dashboard is a view over source receipts and API observations; it is not a second mutable source of truth. SAM owns merge receipts, each repository owns build/release receipts, and the target installation owns local health/update receipts.

## 8. Required receipts

Every automated task produces an append-only record containing:
- task ID, repository, base and head SHA;
- branch, PR URL and dependency PRs;
- changed paths and contract versions;
- agent/automation identity and human reviewers;
- workflow run IDs, required check conclusions and test commands;
- build artifact identifiers/digests and target tuple;
- merge-request/merge state (separate fields);
- release version/publication state;
- rollout ring, install health and rollback outcome where applicable.

Never store secrets, raw user data or private payload contents in the merge receipt. Record opaque references and digests only where needed.

## 9. Implementation and adoption

This policy is implemented in steps:
1. validate the machine-readable rollout contract and fleet allow-list in SAM CI;
2. expose dry-run output first and compare it with GitHub's observed PR/check state;
3. request auto-merge only for low-risk, fully eligible PRs;
4. add cross-repo producer/consumer conformance receipts;
5. connect release artifacts to the canary ring;
6. add target-side health and rollback receipts;
7. enable broad/stable rollout only after platform-specific qualification.

The hourly GitHub maintenance automation remains the recurring fleet observer. This policy does not create a duplicate scheduler. A future recurring job must reuse the same task envelope, allow-list, exact-SHA evidence and audit trail.

## 10. Completion gate

The control plane is qualified when the validator and its tests pass, the live fleet allow-list matches repository settings, every PR decision is reproducible from its evidence, auto-merge is requested only after all gates, and a representative multi-repository change completes a producer-first rollout with a tested rollback.

This document does not claim that OS image updates, boot-slot rollback, canary installation telemetry or fleet-wide deployment are already implemented. Those require target-side agents/services and explicit permissions in their owning repositories.
