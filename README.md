# SAM: Local Ecosystem Control Center

> **Project Atlas:** [Interactive module explorer](PROJECT_ATLAS.html) · [Architecture map](PROJECT_ATLAS.md) · [Control Center](control-center/index.html)


<p align="center"><strong>A policy-first control plane for safe GitHub pull-request auto-merge.</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

![SAM — project visual preview](docs/uiux/hero.svg)
## Repository map

> **Design system:** [Shared IVHS design system](design-system/README.md) · [Color](design-system/IVHS_COLOR_SYSTEM_V1.md) · [Typography](design-system/TYPOGRAPHY_SYSTEM_V1.md)


> **Experience system:** [IVHS Design System 2027](https://github.com/Ivan-VHS/Reaper/blob/chore/ivhs-experience-system-2026-12/docs/IVHS_DESIGN_SYSTEM_2027.md) · [Local product profile](docs/IVHS_EXPERIENCE_PROFILE.md)

> Portfolio map: [Ivan-VHS project portfolio](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).
> **Unified experience:** [IVHS Unified Experience 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_UNIFIED_EXPERIENCE_2027.md)

> **Design convergence:** [IVHS Visual Convergence 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/PORTFOLIO_DESIGN_CONVERGENCE_2027.md) · [Product naming](https://github.com/Ivan-VHS/Reaper/blob/main/docs/PRODUCT_NAMING_STANDARD.md)

> **Shared experience system:** [IVHS Modern Editorial 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_MODERN_EDITORIAL_2027.md).

> **Product system:** [PRODUCT_SYSTEM.md](PRODUCT_SYSTEM.md)
> **Competitive readiness:** [COMPETITIVE_READINESS.md](COMPETITIVE_READINESS.md)

## What SAM provides

- A local Control Center for the bundled browser workbenches.
- A command-line interface for verification, audit and environment diagnostics.
- Repository-fleet inventory, audit and dry-run operations.
- Workflow and policy inspection based on repository-local configuration.
- Structured reports intended to make repository state and delivery decisions traceable.

## GitHub Studio — Command Deck

Новая операторская панель: [SAM GitHub Studio](github-studio/) объединяет live-подключение к GitHub, список репозиториев, просмотр дерева файлов, пакетную загрузку файлов, draft Release assets, обзор pull requests и workflow runs. В каталоге описано **500 возможностей в 20 модулях**; для каждой указано, доступна ли она в этой версии или находится в roadmap. Это не заявление о том, что все 500 функций уже реализованы.

Быстрый старт, настройка fine-grained token и ограничения загрузки: [GitHub Studio README](github-studio/README.md). Токен остаётся в памяти вкладки. Для крупных бинарных файлов предусмотрена загрузка в черновые GitHub Releases; обычная запись в Git ограничена консервативным лимитом 25 MiB на файл.


![SAM — visual concept board](docs/uiux/concept-board.svg)

> **Visual concept:** [Open board](docs/uiux/concept-board.svg) · [Refresh specification](docs/uiux/CONCEPT_REFRESH_2026.md) — concept reference, not a live build screenshot.

Start the Control Center from the repository root:

~~~bash
python sam_app.py
~~~

By default, SAM binds only to the loopback interface at 127.0.0.1 on port 4170 and can open the local interface in a browser. It does not expose the Control Center on remote network interfaces.

To run without opening a browser:

~~~bash
python sam_app.py ui --no-browser
~~~

## CLI commands

SAM also exposes read-only and dry-run oriented maintenance commands:

~~~bash
python sam_app.py verify
python sam_app.py audit
python sam_app.py doctor
python sam_app.py fleet-list
python sam_app.py fleet-audit
python sam_app.py fleet-dry-run
~~~

Workflow YAML validation requires PyYAML. Install the version pinned in the CLI's diagnostic message when that optional operation is needed.

## Safety and scope

Fleet inspection and dry-run commands report state and proposed work; they do not imply that repositories were changed. A successful audit is not a substitute for reviewing the resulting evidence, permissions or pull-request policy. SAM's local web server is loopback-only.

## Project structure

- sam_app.py — local Control Center entry point.
- tools/samctl.py — command-line control plane.
- .github/ — repository fleet configuration and workflow policies.
- docs/ — architecture and operator documentation.

## Documentation

- [Control Center overview](CONTROL_CENTER.md)
- [Architecture](ARCHITECTURE.md)
- [Getting started](GETTING_STARTED.md)

Force-push is a repository permission, not a merge strategy. It replaces branch history and should be used deliberately. Auto-merge does not require force-push and does not bypass checks or review.

## Language layout

| Language | Implementation surface | Verification |
|---|---|---|
| C# | Risk classification and merge gate | .NET 8 console contract tests |
| TypeScript | Gate decision and speculative queue plan | TypeScript compile + Node tests |
| Go | Queue gate and batch bisection | `go test` |
| Rust | Gate decision and reverse dependency graph | `cargo test` |
| Kotlin | PR lifecycle state machine and gate | Kotlin/JVM contract runner |
| Swift | Ruleset / queue policy evaluator | `swiftc` contract runner |
| PHP | Webhook eligibility arbiter | PHP CLI contract test |
| SQL | PostgreSQL target and merge-attempt schema | PostgreSQL schema smoke test |
| Bash | GitHub CLI fleet auto-merge adapter | Shell syntax and dry-run tests |
| Lua | Bounded token-bucket rate limiter | Lua unit test |
| Zig | Fixed-capacity speculative slot scheduler | `zig test` |
| Haskell | Pure queue-gate predicate | GHC contract runner |
| Erlang | Isolated merge-slot worker | `erlc` + EUnit |
| Malbolge | Sentinel source artifact | Static encoding check; never executed by CI |
| Reaper | Canonical policy contract | Reaper reference CLI `--check` |

## Console presentation

SAM's terminal status output follows the [Console Visual Contract 2027](docs/uiux/SAM_CONSOLE_VISUAL_CONTRACT_2027.md): interactive-only color, explicit status labels, and plain output under `NO_COLOR`, CI capture or redirection.

## Quick start

Run the toolchains available on the current machine:

```sh
make test-go
make test-rust
make test-ts
make test-csharp
make test-php
make test-sql
make test-bash
make test-lua
make test-zig
make test-haskell
make test-erlang
make test-swift
make test-kotlin
```

Run a dry-run against the configured repository fleet (requires `gh`, `jq`, and authenticated GitHub access):

```sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
```

Run the read-only local repository hygiene audit (see [the compaction guide](docs/ECOSYSTEM_COMPACTION.md) for clone layout and measurements):

```sh
make fleet-audit
make test-ecosystem-audit
```

Run Reaper policy validation after installing the Reaper package:

```sh
python -m reaper --check policy/merge_queue_policy.rpr
```

## Configuration

- `.github/federation-repos.json` is the explicit allow-list of repositories SAM may inspect.
- `policy/merge_queue_policy.rpr` defines the canonical queue and force-push policy.
- `contracts/merge_gate.v1.json` contains the cross-language policy constants and shared cases.
- `sql/merge_queue_schema.sql` stores target state and idempotent merge-attempt receipts.

SAM does not accept repository names, merge methods or branch targets from untrusted PR text. External actions require an explicit configured repository and successful policy evaluation.

## Safety boundaries

- The fleet script never uses `gh pr merge` without `--auto`.
- It never adds bypass labels or disables repository rules.
- It does not force-push, delete branches, rewrite tags, or change branch protection.
- It requires a human approval and a non-empty successful check set before requesting auto-merge.
- A missing credential, malformed config, API failure, missing check suite, or ambiguous state is a hard failure / skip, not permission.
- Malbolge is not executed by CI; it is an isolated source artifact.

## Neuro control plane (RVoid and portfolio integration)

SAM now integrates first-party neural work from RVoid/Reaper, Pytyliki, Duck, Kaskad, VentuSample, OPlague and the MEMENTO local-first design constraints. The complete adoption map is in [neuro/docs/NEURO_INTEGRATION_MAP.md](neuro/docs/NEURO_INTEGRATION_MAP.md); copied-source provenance and license boundaries are in [neuro/UPSTREAM_COMPONENTS.md](neuro/UPSTREAM_COMPONENTS.md), with exact source blob pins in [neuro/UPSTREAM_MANIFEST.json](neuro/UPSTREAM_MANIFEST.json).

### Implemented surfaces

- **RVoid route planning:** provider registry, capability/modality matching, local-only default, explicit remote consent, verified remote trust, context/token budgets and deterministic priority selection. Go and TypeScript have executable routers; the canonical Reaper source and fixtures are preserved under `neuro/reaper/`.
- **Native dense runtime:** Pytyliki's C11 Sokk / Above AL / Jumpju / Diogo / Ghostery / SELITOL implementation is integrated with its regression tests. It supports bounded dense feed-forward inference, opt-in one-step SGD, batch inference, privacy-policy validation and federation metadata/quorum validation. The linked memory arena provides typed views, checked slices, bounded allocation and secure wipe primitives.
- **Transformer descriptor:** the RVoid decoder-only Transformer v1 contract (RMSNorm, RoPE, GQA, SwiGLU) and parameter estimator are included. They validate architecture and artifact metadata; they do not load weights or execute Transformer inference.
- **Cognitive/evidence operations:** Rust implements bounded numeric feature extraction, typed composition, evidence-backed inference, model prediction as a hypothesis, and counterexample-driven append-only revision. Reaper's Kontexa module adds a Structural Shield, semantic document chunking, context graph, glossary/numeric QA, deterministic motif timelines and heuristic rhythm/prosody signals. Its optional provider adapter is not invoked automatically and requires a separate admitted host route. Kaskad AXIOM and Vyunenko references remain explicit research specifications. K3-ETM-25 and K3-ETM-114 are retained as research registries and lifecycle plans only; the 2,850-stage snapshot records zero proven, implemented or independently reviewed models. Reaper's NeuroC profile is imported as a read-only neurodata contract: inspect/plan/simulate only, no execute mode, host dispatch or neural write/stimulation.
- **Memory ledger:** Go and PostgreSQL keep only opaque local payload references, hashes, source provenance, purpose and expiry. A trusted local `MemoryConsentVerifier` must validate the explicit consent receipt before storage. Revocation/expiry produces a tombstone plus a payload-deletion request; physical deletion is not claimed until a trusted local storage adapter confirms it.
- **Domain policies:** Reaper fixtures cover Duck user-mode neural admission, Pytyliki read-only neural-capacity recommendations, VentuSample offline worker-only audio processing, OPlague local device/driver evidence with approved host lifecycle operations delegated to its managed transaction executor, and Banka NeuroC metadata-only admission (inspect/plan/simulate, no execute, no neural writes, no host dispatch).

### Run the native neuro tests

```sh
bash scripts/test_neuro_native.sh
```

The full matrix also runs C11, Go, Rust, TypeScript, SQL, Kontexa cognition/document/provider tests, JSON Schema/provenance validation, K3 maturity checks and Reaper neural/NeuroC fixtures in `.github/workflows/polyglot-contracts.yml`. Run local checks with `python scripts/validate_neuro_contracts.py` and `PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v`.

### Maturity and safety boundaries

SAM does not contain trained RVoid weights, a tokenizer, an executable Transformer tensor runtime, GPU backend, multimodal foundation model or secure federated weight-aggregation transport. Pytyliki's C11 code is a bounded dense-network runtime, not a Transformer. SELITOL validates peer metadata only; Ghostery is a policy gate, not an OS sandbox. Kaskad's cognitive terms describe computational operations over typed data and evidence, not human consciousness. Tool calls remain proposals and require a separately granted trusted-host adapter. Remote inference, telemetry, memory persistence and training remain disabled unless an explicit versioned contract and trusted adapter permit them.



## Documentation and governance

- [Documentation index](docs/README.md) — canonical map of policy, contracts and verification.
- [Unified documentation standard](docs/UNIFIED_DOCUMENTATION_STANDARD.md) — shared editorial and semantic rules.
- [Documentation control](docs/DOCUMENTATION_CONTROL.md) — SAM-specific gates and source ownership.
- [Compression and integrity standard](docs/DOCUMENTATION_COMPRESSION_STANDARD.md) — shared lossless consolidation rules.

## New contributor resources

- [Getting started](GETTING_STARTED.md) — build, run, and verify the first supported workflow.
- [FAQ](FAQ.md) — answers to common beginner questions and project boundaries.


## Unified GitHub Control Center

SAM provides one local application for the Ivan-VHS GitHub fleet. Start it from the repository root:

~~~sh
gh auth login
make sam-app
~~~

Open http://127.0.0.1:4173. The Control Center unifies repository inventory, branches, pull requests and reviews, GitHub Actions workflows, issues, releases, access governance, Markdown documentation, local hygiene audits, resource accounting and policy-driven Auto-Merge in one interface. It also supports Issue creation/updates/comments, PR metadata and Draft/Ready transitions, and draft Release preparation with separate publication confirmation.

Operations that can mutate GitHub require explicit confirmation and run through the authenticated local GitHub CLI session. SAM never sends a credential to browser JavaScript. Repository access is constrained by the explicit fleet allow-list. Documentation writes are prepared in a separate branch and pull request; branch protection and rulesets are not weakened or silently rewritten.

The application records local operation receipts, shows partial-permission errors, and distinguishes measured repository/workflow/artifact quantities from actual GitHub billing. See [Control Center operations and security guide](control-center/README.md). The [operations matrix](control-center/OPERATIONS_MATRIX.md) lists supported actions, permissions, sampling limits and administrative operations intentionally kept in GitHub.

~~~sh
make test-control-center
~~~

The UI does not create a second merge policy or actuator. samctl remains the CLI; Reaper and the JSON contracts remain normative; the existing fleet adapter remains the only production path for requesting GitHub Auto-Merge.

## GitHub Workbench

SAM includes six executable read-only tools for PR risk intelligence, dependency and lockfile analysis, repository archaeology, static security scanning, release-train planning and safe file browsing. See [GITHUB_WORKBENCH.md](docs/GITHUB_WORKBENCH.md). Run `make sam-workbench` for the CLI or `make test-workbench` for its tests.

## Commercial 66 visual system

This repository uses the shared [COMMERCIAL 66 palette](design-system/COMMERCIAL_66_COLOR_SYSTEM_V1.md) with [machine-readable tokens](design-system/commercial-66.json). Visual balance target: **60% neutral surfaces / 25% structural contrast / 10% primary accent / 5% supporting and status accents**. SAM identity accent: **Trust Blue** (`#3975A8`). CI eligibility, review, queue and safety states retain their explicit status colors and labels.
