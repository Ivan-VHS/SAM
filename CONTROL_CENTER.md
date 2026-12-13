# SAM — System Control Center

**Главное приложение-навигатор:** `control-center/index.html`

Сводит policy contract, queue planner, Go orchestrator, языковые conformance adapters и GitHub Actuator. Система запрашивает auto-merge; завершённый merge подтверждается только состоянием GitHub.

## Запуск

Из корня репозитория: `python -m http.server 8080 --directory control-center`

Откройте `http://localhost:8080`.

## Проверка

`python control-center/validate.py`

## Главное приложение

**SAM Queue Orchestrator** — `cmd/mq-orchestrator/main.go`

Основная сервисная точка планирования и обработки merge queue.

## Слои проекта

### Системные приложения

- **SAM Control CLI** — `tools/samctl.py`: Инспекция репозитория и проверка workflow-контрактов. [primary]
- **Go Queue Orchestrator** — `cmd/mq-orchestrator/main.go`: Сервисная точка планирования очереди. [partial]

### Вспомогательные приложения

- **Fleet Auto-Merge Adapter** — `scripts/fleet_automerge.sh`: Запрос GitHub auto-merge при выполнении policy. [tool]
- **Fast Queue Helper** — `scripts/fast_merge_queue.sh`: Вспомогательная обработка queue workflow. [tool]
- **Auto-Merge Tests** — `scripts/test_fleet_automerge.sh`: Проверки fleet adapter. [tool]

### Системы и подсистемы

- **Merge Gate Contract** — `contracts/merge_gate.v1.json`: Машиночитаемая нормативная merge policy. [docs]
- **Queue Memory Ledger** — `cmd/mq-orchestrator/memory_ledger.go`: Состояние и учёт очереди. [partial]
- **Affected Change Graph** — `src/rust/affected_graph.rs`: Граф зависимостей и impact planning. [partial]
- **TypeScript Merge Gate** — `src/ts/merge-gate.ts`: Реализация gate decision. [partial]

### Фреймворки и полиглот-контракты

- **Neuro Contracts** — `neuro/contracts`: Версионированные system contracts. [docs]
- **Polyglot Adapters** — `src`: Реализации и conformance adapters. [partial]
- **Build Orchestration** — `Makefile`: Корневые инженерные команды. [primary]
- **Architecture** — `ARCHITECTURE.md`: Нормативные границы и безопасность merge workflow. [docs]

### Графика и дизайн

- **Typography System** — `design-system/typography-v1.css`: Общий IVHS типографический слой. [primary]
- **UI / UX Documentation** — `docs/UTKA_UNIFIED_UI_UX_2026.md`: UI patterns и accessibility contract. [docs]

### Остальные программные слои

- **SQL Layer** — `sql`: Схемы и persistent queue data. [partial]
- **Policy Scripts** — `scripts`: GitHub adapter и quality checks. [partial]
- **Neuro Layer** — `neuro`: Дополнительные исследовательские интеграции. [partial]
- **CI Workflows** — `.github/workflows`: Policy and polyglot conformance. [tool]

## Definition of done

Наличие пути в каталоге не означает полной реализации. Готовность подтверждается согласованными кодом, тестами, документацией, совместимостью и CI evidence. Host-приложения, прототипы и документационные контракты маркируются отдельно.
