# Профиль структуры репозитория — SAM

**Общий стандарт:** [Ivan-VHS Repository Structure Standard](https://github.com/Ivan-VHS/DAK/blob/main/docs/REPOSITORY_STRUCTURE_STANDARD.md).  
**Назначение:** Safe Auto-Merge — polyglot policy и merge-queue control plane.

## Каноническая карта

| Область | Канонический путь | Ответственность |
|---|---|---|
| Публичный вход | README*.md, LICENSE, CONTRIBUTING.md, SECURITY.md | Operating model, permissions и границы remote effects |
| Документация | docs/ | Архитектура, языковые adapters, runbooks и verification |
| Каноническая policy | policy/merge_queue_policy.rpr | Единый readable merge-gate contract |
| Машинный контракт | contracts/merge_gate.v1.json | Versioned cross-language requirements |
| Оркестрация | cmd/ | Go control-plane commands и bounded queue primitives |
| Языковые adapters | src/, lua/, neuro/ | Реализации общей policy для конкретных языков/сред |
| Persistence | sql/ | Repository targets, attempts и audit constraints |
| Remote-effect boundary | scripts/fleet_automerge.sh | Единственный adapter, который запрашивает GitHub auto-merge |
| Интерфейсы | control-center/, design-system/, site/ | Host UI, styles и presentation |
| Инструментарий | tools/, scripts/ | Validation и локальные engineering helpers |\n| Операционное управление | docs/REPOSITORY_OFFICE_FINANCE_OPERATIONS_2027.md, contracts/, sql/ | Канонические реестры, роли, изменения, ресурсный учёт и доказательства; без дублирования контрактов и SQL-журналов |
| Автоматизация | .github/workflows/ | CI, contract, language и publication gates |

## Границы владения

- Reaper policy contract является каноническим источником правил; языковые версии — adapters, а не конкурирующие политики.
- GitHub/Bash adapter запрашивает auto-merge; он не должен выполнять немедленный merge или обходить repository rules.
- Очередь/граф планирования и remote mutation — разные этапы.
- Malbolge-сентинел является архивным/учебным артефактом, а не production policy runtime.

## Правила дальнейшей реорганизации

1. Сохранять разделение policy/, contracts/, language adapters, SQL storage и remote adapter.
2. Переносы проверять через Makefile, language conformance, workflow paths и contract references.
3. Не создавать второй исполняемый GitHub adapter.
4. Любой remote effect должен быть permission-scoped, идемпотентным и audit-logged.
5. Для новых языковых реализаций обязательны общие vectors и parity tests.\n6. Реестры должны ссылаться на канонический контракт или журнал; не создавать копии merge policy, merge attempts и audit events.\n7. Операционный стандарт описывает контроль, но сам по себе не доказывает наличие автоматизации или live GitHub settings.
