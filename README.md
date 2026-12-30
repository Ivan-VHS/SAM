# SAM: Local Ecosystem Control Center

> **Project Atlas:** [Architecture map](PROJECT_ATLAS.md) · [Native Control Center guide](control-center/README.md)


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

- A native Tk/ttk desktop control center over the existing SAM read models and canonical CLI.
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

See [SAM language and administration contract](docs/SAM_LANGUAGES_AND_ADMIN_V1.md), [SIL v1](docs/SIL_V1.md), and [administration v1](docs/SAM_ADMINISTRATION_V1.md).


Open the [Visual Help Atlas](VISUAL_HELP_ATLAS.md) for a compact project overview, the relevant visual reference or screenshot, a workflow diagram, first steps, and troubleshooting links.


## Search visibility and product growth

See the [SAM growth, SEO, trust, CRM and ROI playbook](docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md), [offline HTML visibility audit](growth/search_visibility_audit.py) and [Google Sheets measurement workbook](growth/google_sheets_dashboard.gs).
