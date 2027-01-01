# SAM — Sovereign Roadmap 2027.1

**Локальный срез единого портфельного плана; не самостоятельная дорожная карта.**  
Канонический источник: [Reaper / SOVEREIGN-ROADMAP.md](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md)  
Машинный реестр: [sovereign-roadmap.v1.json](https://github.com/Ivan-VHS/Reaper/blob/main/sovereign-roadmap.v1.json)  
Локальная привязка: [sovereign-roadmap.binding.v1.json](sovereign-roadmap.binding.v1.json)  
Репозиторий: Ivan-VHS/SAM · SHA источника `c34b5f187a8f27f731089bf490698934e52e8b80`

## Роль и границы

**GitHub delivery control plane and guarded merge orchestration**  
PR eligibility, required-check evidence, conflict-aware merge queue, decision receipts and remote reconciliation.

- Fail closed on missing, stale, skipped or unknown required checks.
- Distinguish accepted auto-merge request from actual merged state.
- Keep review and repository protection rules authoritative; never bypass them.
- Use idempotent actions and hash-linked audit receipts.

## Единый порядок фаз

S0 — инвентаризация → S1 — Reaper semantics/toolchain → S2 — безопасная автоматизация и SVG quality gate → S3 — OS/hardware evidence → S4 — research/workbenches → S5 — game engine/game → S6 — releases/independent verification.

## Задачи владельца

### SAM-001 — Freeze fail-closed PR eligibility and required-check contracts
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** нет  
**Приёмка:** stale/missing/skipped/unknown checks deny merge eligibility

### SAM-002 — Implement idempotent decision receipts and remote status reconciliation
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** SAM-001  
**Приёмка:** request accepted vs merged distinguished; retries produce no duplicate decisions

### SAM-003 — Plan conflict-aware merge queue with repository-order dependencies
**Фаза:** S2 · **Статус:** planned · **Риск:** medium  
**Зависимости:** SAM-001  
**Приёмка:** deterministic queue ordering and dependency/conflict test matrix

### SAM-004 — Integrate guarded auto-merge only after all policy gates
**Фаза:** S6 · **Статус:** planned · **Риск:** medium  
**Зависимости:** SAM-002, SAM-003, RPR-005  
**Приёмка:** protected-branch, approval, CI and audit enforcement; no bypass path

### SAM-005 — Verify versioned ecosystem contract exchange, domain receipts and actuator evidence
**Фаза:** S2 · **Статус:** planned · **Риск:** high  
**Зависимости:** SAM-001, SAM-002, RPR-004  
**Приёмка:** producer and consumer contract identifiers are immutable/version-pinned; canonical exchange envelope and domain receipt are schema-validated; negative tests reject foreign producers, undeclared contracts, stale head SHAs and payload tampering; actuator request accepted is distinct from merge completed; runtime adapters remain unshipped until separately reviewed

## Глобальное правило SVG

Каждый SVG во всех репозиториях должен быть не менее 209920 байт (205 × 1024). Файл остаётся валидным, визуальный результат и доступность сохраняются; увеличивать размер бессмысленным padding запрещено. Проверку и критерии ведёт RPR-014 в каноническом реестре.

## Завершение

verified требует реализации на точном commit, свежих обязательных checks и artifact/test evidence с SHA-256. Отсутствующие, пропущенные или устаревшие проверки не считаются PASS. Приоритеты, зависимости и статус меняются только в каноническом реестре Reaper.
