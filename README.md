<!-- SAM README · English · top-tier repository identity v1 -->
<!-- SAM / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="SAM editorial identity cover" width="100%" />
<h1>SAM — GitHub Delivery Control Center</h1>
<p><strong>A policy-first control plane for pull-request evidence, merge queues and guarded auto-merge.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
</div>

## Overview

SAM brings a local Control Center and CLI onto one shared policy, queue-planning, audit and reconciliation core. It evaluates whether a pull request has the required evidence, records the decision and checks remote GitHub state after an action. The goal is predictable delivery with an auditable trail, not a shortcut around repository rules.

## Delivery capabilities

- Fail-closed eligibility: require current review and status-check evidence before a pull request is eligible.
- Queue planning: organize eligible pull requests into reviewable merge-queue plans.
- Decision receipts: preserve idempotent decisions and evidence for later inspection.
- Guarded auto-merge: request GitHub auto-merge through one controlled actuator.
- Remote reconciliation: distinguish an accepted request from a pull request that is actually merged.
- Shared policy core: keep the local Control Center and CLI on the same decision path.
- Repository operations consume documented policy contracts and the productivity-action catalogue.

## Decision and reconciliation flow

```text
Collect pull-request state → verify required evidence → evaluate policy → plan queue → request the permitted action → reconcile remote state.
```

## Quick start

```bash
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
make fleet-audit
make test-ecosystem-audit
```

## Safety and authority

SAM does not bypass branch protection, required reviews or status checks. An accepted auto-merge request is not reported as a completed merge; the remote pull-request state must be reconciled before the final outcome is recorded.

## Architecture ownership

Reaper decides whether an operation is admissible and records policy evidence. The host adapter performs remote GitHub effects and must reconcile the actual remote state before reporting completion.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Merge-gate contract](config/contracts/merge_gate.v1.json)
- [Control Center](docs/control-center/)
- [Reaper application core](src/reaper/application_core.rpr)
- [Reaper command shell](src/cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Audit and verification

Run the audit and ecosystem verification targets shown above. Remote completion must always be based on a reconciled GitHub state, not only on an accepted API request.

## Contributing and license

Contributions should follow [CONTRIBUTING.md](docs/CONTRIBUTING.md). Licensing terms are in [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). Repository protection and required evidence remain authoritative.</sub>

## Visual identity and evidence

The cover is a brand asset, not a control-center screenshot. Workflow diagrams illustrate policy flow and are not proof that a particular GitHub action completed. A real product capture must come from a named build and must not expose credentials, private repository data or live access tokens. Delivery claims remain anchored to reconciled GitHub state, pull-request head SHA and required checks.

---

> 证据先行，合并有度。
