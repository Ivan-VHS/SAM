# Ветки и версии — SAM

`main` — источник политики и release state. Изменения веди в краткоживущих `feat/`, `fix/`, `docs/`, `test/`, `refactor/`, `ci/`, `release/` или `hotfix/` ветках. Не вводи ещё одну постоянную integration branch без конкретной причины.

## Что версионировать отдельно
- Canonical policy contract (Reaper).
- Adapter input/output contract и GitHub API assumptions.
- Queue planning schema и affected-graph representation.
- SQL persistence schema.
- Language adapter compatibility matrix.
- Release/package version SAM.

Изменение policy conditions требует тестов для каждого условия и обратных/неоднозначных случаев. Breaking policy semantics или persisted schema changes требуют MAJOR version либо новой schema version с миграцией.

## SemVer и выпуск
Для программного выпуска — `vMAJOR.MINOR.PATCH`: несовместимый policy/API/schema — MAJOR; совместимая policy capability — MINOR; bug fix — PATCH. Сохраняй canonical policy hash, adapter matrix, release notes, migration note и checksums для бинарных артефактов.

PR обязан включать parity fixtures, dry-run, exact command output и SHA CI-run. Не делай автослияние PR с изменением policy только на основании документации.