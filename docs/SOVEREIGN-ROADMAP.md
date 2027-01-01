# SAM — Sovereign Roadmap 2027.1

**Срез единого портфельного плана.** Самостоятельной дорожной картой этот файл не является.  
**Канонический источник:** [Ivan-VHS/Reaper / SOVEREIGN-ROADMAP.md](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md)  
**Машинный реестр:** [sovereign-roadmap.v1.json](https://github.com/Ivan-VHS/Reaper/blob/main/sovereign-roadmap.v1.json)  
**Локальная привязка:** sovereign-roadmap.binding.v1.json  
**Версия:** 2027.1 · **Репозиторий:** Ivan-VHS/SAM

## Назначение и границы

**Роль:** GitHub delivery control plane and guarded merge orchestration.  
**Фокус:** PR eligibility, required-check evidence, conflict-aware merge queue, decision receipts and remote reconciliation.

- Fail closed on missing, stale, skipped or unknown required checks.
- Distinguish accepted auto-merge request from actual merged state.
- Keep review and repository protection rules authoritative; never bypass them.
- Use idempotent actions and hash-linked audit receipts.

## Порядок портфеля

- **S0:** единая инвентаризация, владение, binding и консолидация документов.
- **S1:** семантика и toolchain Reaper.
- **S2:** типизированные межрепозиторные контракты и безопасная автоматизация.
- **S3:** нативная система, hardware и evidence.
- **S4:** исследовательские и производственные workbenches.
- **S5:** игровой движок и игра-клиент.
- **S6:** релизы, совместимость и независимая проверка.

Локальный список ниже показывает только задачи-владельцы этого репозитория. Зависимости и статусы синхронизируются с каноническим JSON. Нельзя переупорядочивать задачи локально или считать зависимость выполненной без receipt.

## Задачи репозитория

### SAM-001 — Freeze fail-closed PR eligibility and required-check contracts
**Фаза:** S2 · **Статус:** planned  
**Зависимости:** нет  
**Приёмка:** stale/missing/skipped/unknown checks deny merge eligibility

### SAM-002 — Implement idempotent decision receipts and remote status reconciliation
**Фаза:** S2 · **Статус:** planned  
**Зависимости:** SAM-001  
**Приёмка:** request accepted vs merged distinguished; retries produce no duplicate decisions

### SAM-003 — Plan conflict-aware merge queue with repository-order dependencies
**Фаза:** S2 · **Статус:** planned  
**Зависимости:** SAM-001  
**Приёмка:** deterministic queue ordering and dependency/conflict test matrix

### SAM-004 — Integrate guarded auto-merge only after all policy gates
**Фаза:** S6 · **Статус:** planned  
**Зависимости:** SAM-002, SAM-003, RPR-005  
**Приёмка:** protected-branch, approval, CI and audit enforcement; no bypass path

## Критерий завершения

Статус **verified** допустим только при наличии результата реализации на точном commit, свежих успешных обязательных checks и artifact/test evidence с SHA-256. Отсутствующие или устаревшие данные не являются PASS.

## Исполнение

Reaper формирует порядок и проверяет условия. Реализация производится в этом репозитории его нативными инструментами и языками. До прохождения S2 удалённое автономное изменение репозитория запрещено; локальные изменения — только на чистой topic branch с явным подтверждением, ограниченными путями и восстановлением.
