# SAM — Safe Auto-Merge

<!-- README_LANGUAGE_SWITCHER -->
**Read this in:** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->

![SAM — project visual preview](docs/uiux/hero.svg)
## Repository map

Compact navigation by function; all source paths remain unchanged.

- **Engine:** [src/](src/) · [cmd/](cmd/) · [neuro/](neuro/) · [lua/](lua/) · [sql/](sql/) · [reaper/](reaper/)
- **Contracts + federation:** [contracts/](contracts/) · [Ecosystem.Contracts/](Ecosystem.Contracts/) · [Ecosystem.Contracts.SmokeTests/](Ecosystem.Contracts.SmokeTests/) · [ecosystem/](ecosystem/) · [federation/](federation/)
- **Control surfaces:** [dashboard/](dashboard/) · [ui/](ui/) · [control-center/](control-center/) · [mini-apps/](mini-apps/) · [site/](site/) · [design-system/](design-system/)
- **Docs + tests:** [docs/](docs/) · [tests/](tests/)
- **Build + automation:** [.github/](.github/) · [scripts/](scripts/) · [tools/](tools/) · [integrations/](integrations/)
- **Policy + governance:** [policy/](policy/) · [audit/](audit/) · [.architecture/](.architecture/) · [.knowledge/](.knowledge/) · [.migration/](.migration/) · [.vhs/](.vhs/)
## Operating model

- **Reaper** is the canonical readable policy contract.
- **GitHub / Bash adapter** performs real repository queries and requests GitHub auto-merge through `gh`. It never calls an immediate merge command.
- **Language adapters** implement the same eligibility decision and are tested independently.
- **Go / Rust / TypeScript** host queue and affected-graph planning primitives.
- **SQL** stores repository targets and merge attempts with idempotency and audit constraints.
- **Malbolge** is archival / educational only; it is not loaded by the merge worker.

The languages are complementary implementation surfaces, not fifteen competing merge controllers. Only the GitHub adapter has network-side effects.

## Canonical merge gate

A PR can be queued only when all conditions hold:

1. The PR is open and not a draft.
2. The title follows the Conventional Commits form used by SAM.
3. Required CI checks are present and successful.
4. The required human approval count is met (default: one).
5. Review threads are resolved.
6. The PR explicitly opts into auto-merge.
7. No blocking label is present.
8. GitHub still accepts the request under repository rules and merge-queue policy.

The fleet adapter fails closed when review or check data is absent, pending, failed, cancelled, skipped, or otherwise ambiguous. It requests **auto-merge**; GitHub performs the final merge only after the repository's own requirements pass.

## Repository settings (verified)

The current GitHub API inspection for `Ivan-VHS/SAM` reports:

| Setting | Observed value |
|---|---|
| GitHub auto-merge | Enabled |
| `main` branch metadata | `protected: true` |
| Required status-check enforcement | Off; no required contexts/checks listed in branch metadata |
| Active repository ruleset | `SAM`, targeting all branches (including the default branch) |
| Rules in the inspected ruleset | One `deletion` rule |
| Ruleset bypass actors | None |
| `non_fast_forward` rule | Not present in the inspected ruleset |
| Classic branch-protection details | Not accessible to the current GitHub integration (HTTP 403) |

This is a deliberately narrow statement of observed API data, not a full security certification. The active ruleset does contain a deletion rule; it is not an empty ruleset. Because required status-check enforcement is reported as off and the classic protection details could not be read, do not assume that fresh CI checks are enforced on `main`. Review branch protection and required checks in GitHub repository settings before relying on auto-merge for delivery safety.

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

## Install SAM packages

Use the local package manager for catalogue entries that are independently installable. From the repository root:

```sh
python .ivhs-package-manager/installer.py
python .ivhs-package-manager/installer.py list
python .ivhs-package-manager/installer.py install <package-id> --target ~/Applications/SAM
python .ivhs-package-manager/installer.py verify --target ~/Applications/SAM
```

The install root is `~/Applications/SAM`; selected entries are placed in their own subfolders. Use IDs shown by `list`. These are user-space source/tool packages, not a prebuilt desktop release; no SAM GitHub Release archive is currently published. See the [installer guide](.ivhs-package-manager/README.md) and [package catalogue](.ivhs-package-manager/catalog.json).

## Developer quick start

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

SAM now integrates first-party neural work from RVoid/Reaper, Pytyliki, DAK, Kaskad, VentuSample, OPlague and the MEMENTO local-first design constraints. The complete adoption map is in [neuro/docs/NEURO_INTEGRATION_MAP.md](neuro/docs/NEURO_INTEGRATION_MAP.md); copied-source provenance and license boundaries are in [neuro/UPSTREAM_COMPONENTS.md](neuro/UPSTREAM_COMPONENTS.md), with exact source blob pins in [neuro/UPSTREAM_MANIFEST.json](neuro/UPSTREAM_MANIFEST.json).

### Implemented surfaces

- **RVoid route planning:** provider registry, capability/modality matching, local-only default, explicit remote consent, verified remote trust, context/token budgets and deterministic priority selection. Go and TypeScript have executable routers; the canonical Reaper source and fixtures are preserved under `neuro/reaper/`.
- **Native dense runtime:** Pytyliki's C11 Sokk / Above AL / Jumpju / Diogo / Ghostery / SELITOL implementation is integrated with its regression tests. It supports bounded dense feed-forward inference, opt-in one-step SGD, batch inference, privacy-policy validation and federation metadata/quorum validation. The linked memory arena provides typed views, checked slices, bounded allocation and secure wipe primitives.
- **Transformer descriptor:** the RVoid decoder-only Transformer v1 contract (RMSNorm, RoPE, GQA, SwiGLU) and parameter estimator are included. They validate architecture and artifact metadata; they do not load weights or execute Transformer inference.
- **Cognitive/evidence operations:** Rust implements bounded numeric feature extraction, typed composition, evidence-backed inference, model prediction as a hypothesis, and counterexample-driven append-only revision. Reaper's Kontexa module adds a Structural Shield, semantic document chunking, context graph, glossary/numeric QA, deterministic motif timelines and heuristic rhythm/prosody signals. Its optional provider adapter is not invoked automatically and requires a separate admitted host route. Kaskad AXIOM and Vyunenko references remain explicit research specifications. K3-ETM-25 and K3-ETM-114 are retained as research registries and lifecycle plans only; the 2,850-stage snapshot records zero proven, implemented or independently reviewed models. Reaper's NeuroC profile is imported as a read-only neurodata contract: inspect/plan/simulate only, no execute mode, host dispatch or neural write/stimulation.
- **Memory ledger:** Go and PostgreSQL keep only opaque local payload references, hashes, source provenance, purpose and expiry. A trusted local `MemoryConsentVerifier` must validate the explicit consent receipt before storage. Revocation/expiry produces a tombstone plus a payload-deletion request; physical deletion is not claimed until a trusted local storage adapter confirms it.
- **Domain policies:** Reaper fixtures cover DAK user-mode neural admission, Pytyliki read-only neural-capacity recommendations, VentuSample offline worker-only audio processing, OPlague local device/driver evidence with approved host lifecycle operations delegated to its managed transaction executor, and Banka NeuroC metadata-only admission (inspect/plan/simulate, no execute, no neural writes, no host dispatch).

### Run the native neuro tests

```sh
bash scripts/test_neuro_native.sh
```

The full matrix also runs C11, Go, Rust, TypeScript, SQL, Kontexa cognition/document/provider tests, JSON Schema/provenance validation, K3 maturity checks and Reaper neural/NeuroC fixtures in `.github/workflows/polyglot-contracts.yml`. Run local checks with `python scripts/validate_neuro_contracts.py` and `PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v`.

### Maturity and safety boundaries

SAM does not contain trained RVoid weights, a tokenizer, an executable Transformer tensor runtime, GPU backend, multimodal foundation model or secure federated weight-aggregation transport. Pytyliki's C11 code is a bounded dense-network runtime, not a Transformer. SELITOL validates peer metadata only; Ghostery is a policy gate, not an OS sandbox. Kaskad's cognitive terms describe computational operations over typed data and evidence, not human consciousness. Tool calls remain proposals and require a separately granted trusted-host adapter. Remote inference, telemetry, memory persistence and training remain disabled unless an explicit versioned contract and trusted adapter permit them.




## MEMENTO × Ynifed integration

SAM exposes a unified context-and-decision bridge while preserving product ownership:

- **MEMENTO** provides typed RIFT records, lifecycle, local snapshots, history and recovery.
- **Ynifed** provides the decision archive, YNI repository graph, YNQ/NQL contracts, evidence provenance and proof outcomes.
- **SAM** validates cross-links between context records, decisions and shared evidence; the Control Center shows capability maturity and source contracts.

Open the [MEMENTO × Ynifed capability surface](control-center/index.html#integrations) or read the [integration architecture](docs/integrations/MEMENTO_YNIFED_BRIDGE.md). The bridge contract is [versioned JSON](contracts/memento_ynifed_bridge.v1.json), with Go conformance tests in `cmd/mq-orchestrator/internal/knowledgebridge`.

The current Go bridge is a pure validator. It does not yet provide authenticated CRUD endpoints, remote peer transport, cloud sync, a Z3 solver, or persistence adapters for the complete MEMENTO and Ynifed applications. The existing SAM memory ledger remains a separate local-first metadata adapter; it does not store MEMENTO payload bytes.

## Documentation and governance

- [Documentation index](docs/README.md) — canonical map of policy, contracts and verification.
- [Unified documentation standard](docs/UNIFIED_DOCUMENTATION_STANDARD.md) — shared editorial and semantic rules.
- [Documentation control](docs/DOCUMENTATION_CONTROL.md) — SAM-specific gates and source ownership.
- [Repository Office & Financial Operations 2027](docs/REPOSITORY_OFFICE_FINANCE_OPERATIONS_2027.md) — records control, operational accounting, FinOps, role separation and audit evidence.
- [Compression and integrity standard](docs/DOCUMENTATION_COMPRESSION_STANDARD.md) — shared lossless consolidation rules.

## New contributor resources

- [Getting started](GETTING_STARTED.md) — build, run, and verify the first supported workflow.
- [FAQ](FAQ.md) — answers to common beginner questions and project boundaries.


## Application consolidation

SAM is the canonical control plane for the Ivan-VHS repository fleet. The same reusable GitHub Actions contract is called by each project, while each repository keeps its own native build and test workflows.

Install the small YAML parser once, then run the same CLI from the SAM checkout:

```sh
python -m pip install PyYAML==6.0.2
python tools/samctl.py verify --repo ../Pytyliki
python tools/samctl.py audit --repo ../Reaper --format json
python tools/samctl.py fleet list
python tools/samctl.py fleet dry-run
```

Use `make sam-verify`, `make sam-audit`, `make fleet-list`, or `make fleet-dry` from this repository. The live queue command is deliberately explicit: `python tools/samctl.py fleet request --confirm`.

The fleet adapter only requests GitHub auto-merge. It never performs an immediate merge, force-push, branch rewrite, or protection bypass. A PR must carry the configured `automerge` label, target an allow-listed base branch, use a Conventional Commit title, have a human approval on its exact current head SHA, have all review threads resolved, pass every reported check, and pass the named SAM workflow contract. Fork PRs and blocking labels are rejected by default. GitHub remains responsible for the final merge decision under repository rules.

The reusable workflow audits YAML structure and repository workflow drift; it does not replace project-specific builds, tests, sanitizers, native toolchains, or release qualification. Those remain owned by each repository.

## Portable application and cross-repository installation

SAM is distributed as **SAM Ecosystem App**: one downloadable source application with the SAM control plane, local Control Center and merge-policy workbench, plus versioned registration contracts for MEMENTO and Ynifed.

- Packaging workflow: [.github/workflows/standalone-release.yml](.github/workflows/standalone-release.yml) creates ZIP and TAR.GZ archives from the exact source commit and attaches them to releases tagged `sam-v*`.
- Installer and module manifest: [distribution/standalone/](distribution/standalone/).
- Install into an existing Git checkout: `python distribution/standalone/install.py --repo ../YourProject`.
- Module registrations are disabled by default. The installer creates a read-only reusable GitHub Actions workflow pinned to the reviewed SAM commit and a local `.sam/modules.v1.json` registry. It does not write credentials, change repository settings, or push files.
- MEMENTO's SAM-side local metadata ledger is included; payload storage remains local and requires a trusted host adapter. Ynifed is currently an integration contract, not a bundled executable runtime.

See the [portable distribution guide](distribution/standalone/README.md) for installation, verification and module maturity boundaries.

Run the downloadable local application with `python sam_app.py`; it opens the Control Center on loopback. The same package exposes the local CLI and standalone GitHub installer. See the [portable distribution guide](distribution/standalone/README.md).

## Commercial 66 visual system

This repository uses the shared [COMMERCIAL 66 palette](design-system/COMMERCIAL_66_COLOR_SYSTEM_V1.md) with [machine-readable tokens](design-system/commercial-66.json). Visual balance target: **60% neutral surfaces / 25% structural contrast / 10% primary accent / 5% supporting and status accents**. SAM identity accent: **Trust Blue** (`#3975A8`). CI eligibility, review, queue and safety states retain their explicit status colors and labels.

## Polyglot Native

Optional native interop module: [ABI, build instructions and project-specific boundaries](modules/polyglot-native/README.md) · [C ABI header](modules/polyglot-native/include/ivhs_polyglot.h) · [smoke test](modules/polyglot-native/tests/polyglot_smoke.c).

## Product core audit

The selected main-application modules, observed implementation status, source paths and productization gates are recorded in [PRODUCT_CORE_AUDIT_V1.json](product-core/PRODUCT_CORE_AUDIT_V1.json). The manifest is an audited selection and integration contract; its status labels do not claim runtime or release verification.
