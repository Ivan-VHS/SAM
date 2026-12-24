# План реорганизации дерева — SAM

**Базовый профиль:** [REPOSITORY_STRUCTURE_PROFILE.md](REPOSITORY_STRUCTURE_PROFILE.md).  \n**Операционный стандарт:** [REPOSITORY_OFFICE_FINANCE_OPERATIONS_2027.md](REPOSITORY_OFFICE_FINANCE_OPERATIONS_2027.md).  
**Основной контур:** Safe Auto-Merge — canonical merge policy, language adapters и контролируемый GitHub auto-merge request path.

## Сохраняемые канонические области

- `policy/merge_queue_policy.rpr` — canonical readable policy.
- `contracts/merge_gate.v1.json` — machine-readable contract.
- `cmd/` — orchestration commands.
- `src/`, `lua/`, `neuro/` — language adapters.
- `sql/` — persistence contracts.
- `scripts/fleet_automerge.sh` — единственная remote-effect adapter.
- `docs/`, `tools/`, `control-center/`, `.github/workflows/` — guidance, validation, presentation and CI.

## Приоритетные действия

1. Проверять parity всех language adapters по общим valid/invalid vectors.
2. Сохранять policy source единственным нормативным местом; generated snapshots должны иметь ясное происхождение.
3. Сверить Go/Rust/TypeScript queue planning и SQL persistence с canonical eligibility contract.
4. Удерживать GitHub side effect в одном adapter; он запрашивает auto-merge и не исполняет bypass/immediate merge.
5. Проверить идемпотентность, permission scope, audit records, fail-closed behavior и обработку missing/pending/failed checks.
6. Раздельно тестировать local policy evaluation и remote GitHub request boundary.\n7. Сверять документацию, реестры изменений, исключения, доступы, зависимости, релизы и измеренное потребление ресурсов с их каноническими источниками.\n8. Не создавать новые реестры, пока не проверены существующие JSON-контракты, SQL-журналы и GitHub metadata.

## Что не делать

Не создавать второй auto-merge worker/CLI side effect; не позволять языковым реализациям расходиться по правилам; не объединять queue planner с удалённым merge mutation.

## Критерий завершения

Общий contract suite подтверждает parity, remote mutation имеет один ограниченный путь, а все разрешения и branch rules проверяются отдельно от документации.