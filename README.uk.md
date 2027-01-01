<!-- SAM README · Українська · top-tier repository identity v1 -->
<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%" />
<img src="src/ui/sam-control-room-radar.svg" alt="SAM control-room radar visualization" width="100%" />

# SAM — центр керування доставленням GitHub

**Площина керування з пріоритетом політик для доказів Pull Request, черг злиття та контрольованого auto-merge.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Pull request delivery" />
<img src="https://img.shields.io/badge/Policy-Fail--closed-d4af37?style=for-the-badge" alt="Fail-closed policy" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI and Control Center" />
</div>

## Огляд

SAM об’єднує локальний Control Center і CLI на спільному ядрі політик, планування черг, аудиту та узгодження стану. Система перевіряє, чи має Pull Request необхідні докази, фіксує рішення та перевіряє віддалений стан GitHub після дії. Мета — передбачуване доставлення зі слідом аудиту, а не обхід правил репозиторію.

## Можливості доставлення

- Правило fail-closed: перед допуском Pull Request потрібні актуальні докази перевірки та статусних тестів.
- Планування черги: організація допущених Pull Request у плани черги злиття, придатні для перегляду.
- Квитанції рішень: збереження ідемпотентних рішень і доказів для подальшої перевірки.
- Контрольований auto-merge: запит на auto-merge GitHub через єдиний керований механізм.
- Узгодження віддаленого стану: розрізнення прийнятого запиту та фактично злитого Pull Request.
- Спільне ядро політик: однаковий шлях ухвалення рішень для локального Control Center і CLI.
- Операції з репозиторіями використовують документовані контракти політик і каталог продуктивних дій.

## Процес рішення та узгодження

```text
Зібрати стан Pull Request → перевірити докази → оцінити політику → спланувати чергу → запросити дозволену дію → звірити віддалений стан.
```

## Швидкий старт

```bash
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
make fleet-audit
make test-ecosystem-audit
```

## Безпека й повноваження

SAM не обходить захист гілок, обов’язкові перевірки чи статусні тести. Прийнятий запит auto-merge не вважається завершеним злиттям; перед фіксацією результату потрібно звірити фактичний віддалений стан Pull Request.

## Розподіл відповідальності

Reaper визначає допустимість операції та фіксує докази політики. Хост-адаптер виконує віддалені дії GitHub і має звірити фактичний стан перед повідомленням про завершення.

## Документація

- [Architecture](docs/ARCHITECTURE.md)
- [Merge-gate contract](config/contracts/merge_gate.v1.json)
- [Control Center](docs/control-center/)
- [Reaper application core](src/reaper/application_core.rpr)
- [Reaper command shell](src/cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Аудит і перевірка

Run the audit and ecosystem verification targets shown above. Remote completion must always be based on a reconciled GitHub state, not only on an accepted API request.

## Участь і ліцензія

Contributions should follow [CONTRIBUTING.md](docs/CONTRIBUTING.md). Licensing terms are in [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). Repository protection and required evidence remain authoritative.</sub>
