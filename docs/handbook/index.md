# SAM — руководство по политике и merge queue

![SAM handbook cover](assets/cover.svg)

**Назначение:** безопасная оркестрация eligibility-проверок Pull Request, планирования очередей и запроса GitHub Auto-Merge на основе одного проверяемого policy contract.

## Навигация
- [Учебный маршрут](LEARNING_PATH.md)
- [Карта архитектуры и ролей](ARCHITECTURE_MAP.md)
- [Ветки и версионирование](BRANCHES_AND_VERSIONING.md)
- [Качество и доказуемая готовность](QUALITY_AND_COMPLETION.md)
- [Дополнительные материалы](SUPPLEMENTARY_MATERIALS.md)
- [Дизайн-система](DESIGN_SYSTEM.md)

## Канонические источники

- [README.md](../../README.md)
- [ARCHITECTURE.md](../../ARCHITECTURE.md)
- [GETTING_STARTED.md](../../GETTING_STARTED.md)
- [CONTRIBUTING.md](../../CONTRIBUTING.md)
- [CHANGELOG.md](../../CHANGELOG.md)
- [SECURITY.md](../../SECURITY.md)
- [AGENTS.md](../../AGENTS.md)

## Основной принцип
SAM определяет eligibility и запрашивает Auto-Merge, а GitHub выполняет окончательное объединение только после собственных repository rules, required checks и approvals. SAM не должен обходить проверки или выполнять немедленный merge.

## Fail closed
Отсутствующие, pending, failed, cancelled, skipped или неоднозначные проверки считаются блокирующим/неподтверждённым состоянием. Нельзя превращать неизвестность в разрешение на слияние.