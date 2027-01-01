<!-- SAM README · Українська · top-tier repository identity v1 -->
<!-- SAM / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="SAM editorial identity cover" width="100%" />
<h1>SAM — центр керування доставленням GitHub</h1>
<p><strong>Площина керування з пріоритетом політик для доказів Pull Request, черг злиття та контрольованого auto-merge.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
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

## Візуальна айдентика та докази

Обкладинка — бренд-матеріал, а не скриншот Control Center. Діаграми процесів пояснюють логіку політик і не доводять, що конкретну дію GitHub було завершено. Справжній знімок продукту має походити з конкретної збірки й не розкривати облікові дані, приватні дані репозиторію або активні токени доступу. Твердження про доставку підтверджуються узгодженим станом GitHub, head SHA pull request і обов’язковими перевірками.

---

> 证据先行，合并有度。
