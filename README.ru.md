<!-- SAM README · Русский · top-tier repository identity v1 -->
<!-- SAM / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="SAM editorial identity cover" width="100%" />
<h1>SAM — центр управления доставкой GitHub</h1>
<p><strong>Плоскость управления с приоритетом политик для доказательств Pull Request, очередей слияния и контролируемого auto-merge.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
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

## Визуальная айдентика и доказательства

Обложка — бренд-материал, а не скриншот Control Center. Диаграммы процессов объясняют логику политик и не доказывают, что конкретное действие GitHub завершилось. Настоящий снимок продукта должен происходить из конкретной сборки и не раскрывать учётные данные, приватные данные репозитория или действующие токены доступа. Утверждения о доставке подтверждаются согласованным состоянием GitHub, head SHA pull request и обязательными проверками.

---

> 证据先行，合并有度。
