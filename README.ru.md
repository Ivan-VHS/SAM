<!-- SAM README · Русский · top-tier repository identity v1 -->
<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%" />
<img src="src/ui/sam-control-room-radar.svg" alt="SAM control-room radar visualization" width="100%" />

# SAM — центр управления доставкой GitHub

**Плоскость управления с приоритетом политик для доказательств Pull Request, очередей слияния и контролируемого auto-merge.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Pull request delivery" />
<img src="https://img.shields.io/badge/Policy-Fail--closed-d4af37?style=for-the-badge" alt="Fail-closed policy" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI and Control Center" />
</div>

## Обзор

SAM объединяет локальный Control Center и CLI на общем ядре политик, планирования очередей, аудита и согласования состояния. Система проверяет наличие обязательных свидетельств у Pull Request, записывает решение и сверяет удалённое состояние GitHub после действия. Цель — предсказуемая доставка с аудиторским следом, а не обход правил репозитория.

## Возможности доставки

- Правило fail-closed: до допуска Pull Request требуются актуальные свидетельства ревью и статусных проверок.
- Планирование очереди: организация допущенных Pull Request в проверяемые планы очереди слияния.
- Квитанции решений: сохранение идемпотентных решений и доказательств для последующей проверки.
- Контролируемый auto-merge: запрос auto-merge GitHub через единый управляемый механизм.
- Сверка удалённого состояния: различение принятого запроса и фактически слитого Pull Request.
- Общее ядро политик: единый путь принятия решений для локального Control Center и CLI.
- Операции с репозиториями используют документированные контракты политик и каталог продуктивных действий.

## Процесс принятия решения и сверки

```text
Собрать состояние Pull Request → проверить свидетельства → оценить политику → спланировать очередь → запросить разрешённое действие → сверить удалённое состояние.
```

## Быстрый старт

```bash
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
make fleet-audit
make test-ecosystem-audit
```

## Безопасность и полномочия

SAM не обходит защиту веток, обязательные ревью или статусные проверки. Принятый запрос auto-merge не считается завершённым слиянием; перед фиксацией результата необходимо сверить фактическое удалённое состояние Pull Request.

## Распределение ответственности

Reaper определяет допустимость операции и фиксирует доказательства соблюдения политики. Хост-адаптер выполняет удалённые действия GitHub и обязан сверить фактическое состояние до сообщения о завершении.

## Документация

- [Architecture](docs/ARCHITECTURE.md)
- [Merge-gate contract](config/contracts/merge_gate.v1.json)
- [Control Center](docs/control-center/)
- [Reaper application core](src/reaper/application_core.rpr)
- [Reaper command shell](src/cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Аудит и проверка

Run the audit and ecosystem verification targets shown above. Remote completion must always be based on a reconciled GitHub state, not only on an accepted API request.

## Участие и лицензия

Contributions should follow [CONTRIBUTING.md](docs/CONTRIBUTING.md). Licensing terms are in [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). Repository protection and required evidence remain authoritative.</sub>
