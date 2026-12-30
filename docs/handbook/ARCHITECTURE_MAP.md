# Архитектурная карта SAM

## Роли
| Компонент | Роль |
|---|---|
| Reaper policy | Каноническое читаемое описание eligibility и правил. |
| Language adapters | Независимые реализации одной политики; каждая проверяется отдельно. |
| GitHub/Bash adapter | Запрашивает данные GitHub и просит включить Auto-Merge; единственная surface с внешними side effects. |
| Queue planner | Планирование очередности и зависимостей; чистые расчёты отделяются от выполнения. |
| SQL/data layer | Хранит targets, попытки и idempotency/audit данные в рамках схемы. |
| GitHub rules | Окончательное решение о допустимости merge на стороне GitHub. |

## Eligibility gate
PR открыт и не draft; заголовок соответствует принятому Conventional Commits формату; все обязательные CI checks присутствуют и успешны; необходимое число human approvals набрано; review threads закрыты; есть явное разрешение Auto-Merge; нет blocking labels; GitHub rules позволяют запрос.

## Важная последовательность
Fetch evidence → validate completeness → evaluate canonical policy → record decision → request GitHub Auto-Merge → GitHub enforces repository policy → record final state.

## Запрещённые архитектурные shortcut
- Отсутствующий check не считать passed.
- Skipped/cancelled check не считать успешным без явного policy exception.
- Не подменять Auto-Merge immediate merge.
- Не обходить review, protections или rulesets.
- Не считать локальный eligibility true доказательством, что GitHub уже выполнил merge.