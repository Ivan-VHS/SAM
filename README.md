<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%" />

# SAM — GitHub Delivery Control Center

**A policy-first control plane for pull-request evidence, merge queues and guarded auto-merge.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Pull request delivery" />
<img src="https://img.shields.io/badge/Policy-fail--closed-f0c94a?style=for-the-badge" alt="Fail closed policy" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI and Control Center" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="Four languages" />
</div>

SAM brings a local Control Center and CLI onto one shared policy, queue-planning, audit and reconciliation core. It evaluates whether a pull request has the required evidence, records the decision and checks the remote GitHub state after an action. The goal is predictable delivery with an auditable trail — not a shortcut around repository rules.

## Delivery capabilities

- **Fail-closed eligibility:** require current review and status-check evidence before a pull request is eligible.
- **Queue planning:** organize eligible pull requests into reviewable merge-queue plans.
- **Decision receipts:** preserve idempotent decisions and evidence for later inspection.
- **Guarded auto-merge:** request GitHub auto-merge through one controlled actuator.
- **Remote reconciliation:** distinguish an accepted request from a pull request that is actually merged.
- **Shared policy core:** keep the local Control Center and CLI on the same decision path.
- **Repository operations:** consume documented policy contracts and the productivity-action catalogue.

## Decision path

Collect PR state → verify required evidence → evaluate policy → plan queue → request the permitted action → reconcile remote state.

<img src="ui/sam-control-room-radar.svg" alt="SAM control-room radar visualization" width="100%" />

## Quick start

```sh
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
```

Run repository-level audit targets:

```sh
make fleet-audit
make test-ecosystem-audit
```

## Safety and authority

SAM does not bypass branch protection, required reviews or status checks. An accepted auto-merge request is not reported as a completed merge; the remote pull-request state must be reconciled before the final outcome is recorded.

## Project map

- [Architecture](ARCHITECTURE.md)
- [Merge-gate contract](contracts/merge_gate.v1.json)
- [Control Center](control-center/)
- [Reaper application core](reaper/application_core.rpr)\n- [Reaper command shell](cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)


Reaper decides whether an operation is admissible; the host adapter performs remote GitHub effects and must reconcile the actual remote state.

## Reaper-first architecture

Reaper (`.rpr`) is the canonical language for this repository's application logic, domain rules, workflow orchestration, validation, tests and developer tools. Native components are retained only for the documented platform, ABI, hardware, rendering, media or real-time boundaries. Python is not an accepted target dependency for shipped runtime or first-party tooling; remaining legacy paths are migration work and must be replaced behavior-first with parity evidence. See [Reaper-first architecture](docs/REAPER_FIRST_ARCHITECTURE_V1.md).

## Maintainer

[ Ivan-VHS ](https://github.com/Ivan-VHS) · [Contributing](CONTRIBUTING.md) · [License](LICENSE)

<!-- REPO_LAYOUT_START -->
## Repository Structure

| Path | Description |
| :--- | :--- |
| `src/` | Source code, core runtime, modules, apps, and platform components (28 moved) |
| `tests/` | Tests, conformance suites, benchmarks, audits, and verification evidence (1 moved) |
| `docs/` | Documentation, translations, architecture specs, sites, and licenses (50 moved) |
| `scripts/` | Build manifests, automation scripts, packaging, deploy, and release tooling (11 moved) |
| `config/` | Configuration files, dotfiles, contracts, schemas, policies, assets, and layout map (`config/LAYOUT_MAP.json`) (36 moved) |
| `.github/` | GitHub Actions workflows and repository automation |

> Full path mapping from the previous layout is recorded in [`config/LAYOUT_MAP.json`](config/LAYOUT_MAP.json).
<!-- REPO_LAYOUT_END -->
