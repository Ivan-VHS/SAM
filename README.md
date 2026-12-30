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

**Explore:** [Merge Control Room Experience v1](docs/MERGE_CONTROL_ROOM_EXPERIENCE_V1.md) · [133 Reaper productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [Architecture](ARCHITECTURE.md) · [Merge gate contract](contracts/merge_gate.v1.json) · [Documentation](docs/) · [Releases](https://github.com/Ivan-VHS/SAM/releases) · [License](LICENSE) · [Licensing & collaboration](LICENSING_AND_COLLABORATION.md)

A generated map of the product surfaces, module roots, architecture registries, entry points, tests and CI delivery paths.

Run `python tools/repository_atlas.py` to create `ATLAS.html` (interactive dashboard) and `ATLAS.md` (GitHub-renderable map). Run `python tools/repository_atlas.py --check` to validate discovered architecture JSON files.

The **Repository Atlas** GitHub Actions workflow publishes both reports as a downloadable artifact on pushes to `main`; it can also be started manually from Actions.
