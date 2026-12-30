# SAM: Local Ecosystem Control Center

> **Shared experience system:** [IVHS Modern Editorial 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_MODERN_EDITORIAL_2027.md).

> **Shared experience system:** [IVHS Modern Editorial 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_MODERN_EDITORIAL_2027.md).

> **Shared experience system:** [IVHS Modern Editorial 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_MODERN_EDITORIAL_2027.md).

> **Product system:** [PRODUCT_SYSTEM.md](PRODUCT_SYSTEM.md)
> **Competitive readiness:** [COMPETITIVE_READINESS.md](COMPETITIVE_READINESS.md)

> **Portfolio naming:** [Ivan-VHS Product Naming Standard](https://github.com/Ivan-VHS/Reaper/blob/main/docs/PRODUCT_NAMING_STANDARD.md)

**Главный центр приложения:** [Control Center](control-center/) · [Карта системы](CONTROL_CENTER.md).


![SAM — Gatehouse Queue](docs/uiux/hero.svg)

**Visual atlas:** [Identity Profile](docs/visual-atlas/IDENTITY.md) · [Repository Atlas (SVG)](docs/visual-atlas/atlas.svg) · [Tooling Map (SVG)](docs/visual-atlas/TOOLING.svg).


## Repository handbook

**Experience 2027 adoption:** [90-point portfolio map](docs/EXPERIENCE_2027_ADOPTION_MAP.md) assigns capability owners, acceptance evidence, delivery phases and current implementation PRs; it is explicitly not an implementation-status claim.

SAM coordinates pull-request eligibility, speculative queue planning and repository-level auto-merge. One policy contract is mirrored across C#, TypeScript, Go, Rust, Kotlin, Swift, PHP, SQL, Bash, Lua, Zig, Haskell, Erlang and Reaper. Malbolge is kept as an esoteric-language sentinel artifact and is not used for production policy execution.

## Operating model


> **Experience system:** [IVHS Design System 2027](https://github.com/Ivan-VHS/Reaper/blob/chore/ivhs-experience-system-2026-12/docs/IVHS_DESIGN_SYSTEM_2027.md) · [Local product profile](docs/IVHS_EXPERIENCE_PROFILE.md)

> Portfolio map: [Ivan-VHS project portfolio](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).
> **Unified experience:** [IVHS Unified Experience 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_UNIFIED_EXPERIENCE_2027.md)

> **Design convergence:** [IVHS Visual Convergence 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/PORTFOLIO_DESIGN_CONVERGENCE_2027.md) · [Product naming](https://github.com/Ivan-VHS/Reaper/blob/main/docs/PRODUCT_NAMING_STANDARD.md)

> **Shared experience system:** [IVHS Modern Editorial 2027](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVHS_MODERN_EDITORIAL_2027.md).

> **Product system:** [PRODUCT_SYSTEM.md](PRODUCT_SYSTEM.md)
> **Competitive readiness:** [COMPETITIVE_READINESS.md](COMPETITIVE_READINESS.md)

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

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

> **Visual concept:** [Open board](docs/uiux/concept-board.svg) · [Refresh specification](docs/uiux/CONCEPT_REFRESH_2026.md) — concept reference, not a live build screenshot.

Start the Control Center from the repository root:

~~~bash
python sam_app.py
~~~

The default application is a native Tk/ttk desktop window. It does not start an HTTP server, expose a local web API, or launch a browser. The window reads the existing local actuator model and routes operator commands through `tools/samctl.py`.

The former browser Control Center is not launched by this entry point; its remaining feature surfaces are being migrated in parity-checked stages.

**Explore:** [Merge Control Room Experience v1](docs/MERGE_CONTROL_ROOM_EXPERIENCE_V1.md) · [133 Reaper productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [Architecture](ARCHITECTURE.md) · [Merge gate contract](contracts/merge_gate.v1.json) · [Documentation](docs/) · [Releases](https://github.com/Ivan-VHS/SAM/releases) · [License](LICENSE) · [Licensing & collaboration](LICENSING_AND_COLLABORATION.md)

A generated map of the product surfaces, module roots, architecture registries, entry points, tests and CI delivery paths.

Run `python tools/repository_atlas.py` to create `ATLAS.html` (interactive dashboard) and `ATLAS.md` (GitHub-renderable map). Run `python tools/repository_atlas.py --check` to validate discovered architecture JSON files.

The commands define a verification route, not a universal pass-rate promise. Check CI for the exact commit.

## 8. 🗣️ ERROR DIALECT

Preserve policy decision, PR number/revision, base/head, check and review evidence, GitHub API response, and reconciliation result. Use stable codes only where implementation defines them; no synthetic global error dialect is imposed.

Preserve policy result, pull-request revision, check/review evidence, GitHub response, and reconciliation state. Distinguish blocked, pending, rejected, and merged outcomes.

## 9. 🧬 ABI / TYPE ALGEBRA

`contracts/merge_gate.v1.json` defines the merge-gate contract. Reaper owns the human-readable policy and change-impact layer; SAM owns guarded actuation and queue/reconciliation. GitHub remains the authority for branch rules and final merge state.

## 10. ⏳ TEMPORAL ANCHOR

- Anchor date: **2026-12-28**
- Baseline commit: `292b83dc0822d9a6777327855a698127624fe8cb6303e8b40b0a4eb1e4cb3fff`
- Git tree object: `6cc48bb08b37a43d0c6adcbf677a809ad1e4f79ffe9ae06c68827036ead186cc`

Commit and Git tree IDs identify the exact baseline snapshot; they are native Git object IDs, not a fabricated SHA-3 digest or signed-release claim.

## 11. 🎭 AESTHETIC ARCHETYPE

Dark Architect / Command Rail: black-on-graphite control surface, severe status typography, narrow signal colours, evidence-first tables, and clear separation between planned, requested, pending, blocked, and merged states.

## 12. 🔄 ECOSYSTEM SYMBIOSIS

Reaper supplies policy and impact intelligence. SAM turns authorized decisions into GitHub requests. The ecosystem contract does not transfer repository ownership or override GitHub protection rules.

## 13. 🪦 ANTI-PATTERNS GRAVEYARD

No direct merge bypass. No fabricated approvals. No treating HTTP success as merge completion. No hidden credentials in source. No retry without idempotency. No claiming every catalogued action is enabled for every repository.

## 14. 📜 LICENSE AS COVENANT

Apache License 2.0. Preserve LICENSE, NOTICE, and third-party notices. The README does not add restrictions beyond the actual license.

## 15. ✍️ AUTHORIAL SIGNATURE

Repository owner / maintainer handle: `Ivan-VHS`. No personal GPG fingerprint is asserted; verify signed commits through GitHub metadata.

**Maintainer seal:** Ivan-VHS · SAM · Sovereign Edition 2027

---

<p align="center"><sub>Fail closed. Act once. Reconcile before claiming success.</sub></p>


## 6. 🧩 LANGUAGE AND INTEGRATION TOOLCHAIN

SAM uses **Reaper** as its canonical readable policy language through a pinned upstream reference runtime, and ships **SAM Integration Language (SIL) v1** for deterministic, declarative integration manifests. SIL compiles to a normalized JSON registry; it cannot execute shell commands or hold credentials.

```sh
python tools/samctl.py language info
python tools/samctl.py language install
python tools/samctl.py language verify
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

The local administration CLI validates managed operations, previews retirement of SAM-owned check/CLI registry entries, and cleans only allow-listed generated directories. Retirement is metadata-only; GitHub workflows, branch protection and live required checks are not removed.

```sh
python tools/samctl.py admin validate
python tools/samctl.py admin checks list
python tools/samctl.py admin cli list
python tools/samctl.py admin cleanup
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

## Human Agency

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
