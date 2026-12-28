# SAM — Safe Auto-Merge

<p align="center"><strong>A policy-first control plane for safe GitHub pull-request auto-merge.</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM visual identity and control-plane preview" width="100%"></p>
<p align="center"><sub>Concept preview, not a live operational dashboard.</sub></p>

[Project Atlas](https://cdn.jsdelivr.net/gh/Ivan-VHS/SAM@main/PROJECT_ATLAS.html) · [Manifest](project-atlas/atlas.json) · [Atlas builder](tools/project_atlas.py)

## Overview

SAM evaluates pull-request eligibility, plans merge queues, records idempotent decisions, and reconciles GitHub-side merge state. It is designed as a controlled automation layer: policy evaluation is explicit, rejected transitions remain auditable, and GitHub remains the system that enforces repository protections. Reaper remains the canonical owner of readable merge policy, while SAM provides the operational control plane and guarded actuator path.

## Capabilities

- Fail-closed eligibility checks for required reviews and status checks.
- Merge-queue planning with conflict awareness and auditable decision receipts.
- Reconciliation of GitHub-side auto-merge and pull-request state.
- A single production GitHub actuator with least-privilege permissions.
- 133 Reaper productivity actions across repository, PR, policy, CI, review, queue, audit, and delivery workflows.
- Reaper Capability Forge with 6,448 addressable actions across 64 operational domains, bounded pagination, and one guarded auto-merge request path.

## Decision lifecycle

A pull request enters the process with its base/head identity and available review and CI evidence. SAM evaluates all configured requirements, records why a candidate is eligible or blocked, and places only eligible work into the queue. Before requesting auto-merge, the actuator checks the authorization boundary and sends the request through the configured GitHub integration. Reconciliation then reads the host state; a request is not reported as a completed merge until GitHub confirms that state.

1. Identify the exact pull request revision and target branch.
2. Load required review and CI evidence; reject missing or stale evidence.
3. Evaluate the versioned policy and persist an auditable decision.
4. Submit one authorized, idempotent GitHub auto-merge request.
5. Reconcile the remote state and report only what GitHub confirms.

A merge queue should be observable and explainable. For each candidate, operators need to see the revision being evaluated, outstanding requirements, blockers, queue position, authorization result, GitHub request state, and final host state. These records let a maintainer distinguish a blocked pull request from a failed API request or a request that GitHub accepted but has not yet completed.

## Architecture and trust boundaries

SAM separates policy inputs, eligibility evaluation, queue planning, action authorization, GitHub requests, and result reconciliation. The merge gate is fail-closed: missing or inconclusive evidence does not become approval. Reaper owns the human-readable policy and change-impact analysis; SAM translates approved decisions into bounded GitHub operations. GitHub remains authoritative for branch protection, review requirements, status checks, and the final merge state.

## Audit and reconciliation

Keep every decision traceable to the exact pull-request revision, base branch, required checks, review state, and policy revision. Treat missing permissions, unavailable API data, stale status, and conflicting evidence as blockers rather than inferred approval. Preserve idempotency keys and action receipts so retries do not duplicate a side effect. Check the final GitHub pull-request state after every request; never infer success from an accepted API call alone.

Use a dedicated GitHub installation with only the permissions required by the actuator. Test policy decisions with fixtures and negative cases before enabling writes. A dry-run or mock test does not establish that the production token, installation, or repository rules are correctly configured.

## Quick checks

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## Safety and limitations

SAM requests GitHub auto-merge; it does not immediately merge pull requests or bypass branch protection, approvals, or required checks. GitHub enforces repository rules and may leave a request pending until requirements are satisfied. Queue planning is not a guarantee that future merge conflicts will not arise. The counts of actions describe addressable capabilities, not a promise that every action is enabled for every repository or account.

Do not place production credentials in test fixtures or documentation. Use the least-privilege GitHub installation and review repository settings separately from application policy.

## Engineering quality

Tests should cover eligible and ineligible pull requests, missing reviews, failed or stale checks, stale head commits, permission denial, API timeouts, duplicate delivery, and reconciliation after a pending request. The decision receipt should make the reason for each allow or deny result inspectable.

## Contributing

Changes to merge policy must update the canonical Reaper contract and SAM's corresponding validation tests. Changes to the GitHub actuator must preserve least privilege, explicit authorization, idempotency, and result reconciliation. Add negative tests for missing reviews, failed checks, stale revisions, permission errors, and repeated requests. Never add a credential to source control. Describe whether a test used fixtures, a mock API, or a real GitHub repository.

## Documentation

[133 Reaper productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [Architecture](ARCHITECTURE.md) · [Merge gate contract](contracts/merge_gate.v1.json) · [Reaper change-impact integration](reaper-ops/change_impact.rpr) · [Documentation](docs/) · [Releases](https://github.com/Ivan-VHS/SAM/releases) · [License](LICENSE) · [Licensing & collaboration](LICENSING_AND_COLLABORATION.md)

---

<p align="center"><sub>SAM · Safe Auto-Merge · Policy-first delivery automation · Four languages</sub></p>
