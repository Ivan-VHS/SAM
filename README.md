# SAM — GitHub Delivery Control Center

> A policy-first control plane for reviewing pull-request eligibility, planning merge queues, requesting guarded auto-merge, and reconciling the result.

[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%"></p>
<p align="center"><sub>Visual identity preview — not a live operational dashboard.</sub></p>

SAM brings a local Control Center and CLI onto one shared policy, queue-planning, audit, and reconciliation core. It evaluates whether a pull request has the required evidence, records the decision, and checks the remote GitHub state after an action. The goal is predictable delivery with an auditable trail—not a shortcut around repository rules.

## Delivery capabilities

- **Fail-closed eligibility:** require current review and status-check evidence before a merge request is eligible.
- **Queue planning:** organize eligible pull requests into reviewable merge-queue plans.
- **Decision receipts:** preserve idempotent decisions and evidence for later inspection.
- **Guarded GitHub action:** request GitHub auto-merge through one controlled actuator.
- **Remote reconciliation:** distinguish an accepted request from a pull request that is actually merged.
- **Shared policy core:** keep the local Control Center and CLI on the same decision path.
- **Reaper integration:** consume the documented policy contracts and productivity-action catalogue.

The published Reaper productivity catalogue documents 133 delivery and repository actions. The Capability Forge specification describes 6,448 addressable actions across 64 operational domains; these catalogue figures describe the documented surface, not a promise that every action is enabled in every environment.

## Quick start

Run the local Control Center:

```sh
python sam.py
```

Inspect CLI options:

```sh
python sam.py --help
```

Run the repository audit targets:

```sh
make fleet-audit
make test-ecosystem-audit
```

Configure the GitHub integration and permissions before requesting remote actions.

## Safety and authority

SAM does not bypass branch protection, required reviews, or required status checks. It requests GitHub auto-merge; GitHub remains responsible for enforcing repository rules and completing the merge when its conditions are met.

A successful API request is not proof of a completed merge. SAM keeps the request, decision, and reconciled remote state distinct. Missing, stale, or inconclusive evidence must fail closed. Side-effecting operations must remain idempotent and auditable.

## Explore the implementation

- [Architecture](ARCHITECTURE.md)
- [Merge gate contract](contracts/merge_gate.v1.json)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Documentation](docs/)
- [Releases](https://github.com/Ivan-VHS/SAM/releases)
- [Contributing](CONTRIBUTING.md) · [License](LICENSE)

## Search terms

GitHub auto-merge automation · pull request policy gate · merge queue planner · CI status checks · review eligibility · GitHub delivery control plane · audit receipts · repository automation
