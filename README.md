# SAM — Safe Auto-Merge

<p align="center"><strong>A policy-first control plane for safe GitHub pull-request auto-merge.</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM visual identity and control-plane preview" width="100%"></p>
<p align="center"><sub>Visual concept preview, not a live operational dashboard.</sub></p>

## Project Atlas

[Open the interactive project map](https://cdn.jsdelivr.net/gh/Ivan-VHS/SAM@main/PROJECT_ATLAS.html) · [Machine-readable manifest](project-atlas/atlas.json) · [Builder and validation](tools/project_atlas.py)

## Project Atlas

[Open the interactive project map](PROJECT_ATLAS.html) · [Machine-readable manifest](project-atlas/atlas.json) · [Builder and validation](tools/project_atlas.py)

## Overview

SAM evaluates pull-request eligibility, plans merge queues, records idempotent decisions, and reconciles host results. Reaper remains the canonical owner of readable merge policy.

## Highlights

- Fail-closed eligibility checks for reviews and required status checks.
- Queue planning and auditable decision receipts.
- Reconciliation of GitHub-side merge state.
- One production GitHub actuator with least-privilege permissions.
- 133 Reaper productivity actions for repository, PR, policy, CI, review, queue, audit and delivery operations.
- Reaper Capability Forge with 6,448 addressable actions across 64 operational domains, bounded pagination and one guarded auto-merge request path.

## Quick check

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## Safety boundary

SAM requests GitHub auto-merge; it does not immediately merge pull requests or bypass branch protection, approvals, or required checks. GitHub remains responsible for enforcing repository rules.

**Explore:** [133 Reaper productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [Architecture](ARCHITECTURE.md) · [Merge gate contract](contracts/merge_gate.v1.json) · [Documentation](docs/) · [Releases](https://github.com/Ivan-VHS/SAM/releases) · [License](LICENSE)
## Repository Atlas

A generated map of the product surfaces, module roots, architecture registries, entry points, tests and CI delivery paths.

Run `python tools/repository_atlas.py` to create `ATLAS.html` (interactive dashboard) and `ATLAS.md` (GitHub-renderable map). Run `python tools/repository_atlas.py --check` to validate discovered architecture JSON files.

The **Repository Atlas** GitHub Actions workflow publishes both reports as a downloadable artifact on pushes to `main`; it can also be started manually from Actions.
