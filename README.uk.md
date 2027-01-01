<div align="center">
<img src="docs/uiux/hero.svg" alt="Візуальна концепція центру доставки SAM" width="100%" />

# SAM — центр керування доставкою GitHub

**Контур політик, доказів pull request, черг злиття та захищеного auto-merge.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Доставка pull request" />
<img src="https://img.shields.io/badge/Policy-fail--closed-f0c94a?style=for-the-badge" alt="Політика fail-closed" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI та Control Center" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="Чотири мови" />
</div>

SAM поєднує локальний Control Center і CLI навколо спільного ядра політик, планування черг, аудиту та звіряння. Система перевіряє наявність обов’язкових доказів для pull request, записує рішення та перевіряє віддалений стан GitHub після дії. Мета — передбачувана доставка з перевірюваною історією, а не обхід правил репозиторію.

## Можливості доставки

- **Fail-closed допуск:** вимагати актуальні відгуки та перевірки статусу перед допуском pull request.
- **Планування черг:** організовувати придатні pull request у перевірювані плани черги злиття.
- **Квитанції рішень:** зберігати ідемпотентні рішення та докази для подальшого аналізу.
- **Захищений auto-merge:** запитувати GitHub auto-merge через один контрольований виконавець.
- **Віддалене звіряння:** відрізняти прийнятий запит від фактично злитого pull request.
- **Спільне ядро політик:** використовувати один шлях ухвалення рішень у локальному Control Center та CLI.
- **Операції з репозиторіями:** використовувати задокументовані контракти політик і каталог дій.

## Шлях ухвалення рішення

Отримати стан PR → перевірити докази → оцінити політику → спланувати чергу → запросити дозволену дію → звірити віддалений стан.

<img src="ui/sam-control-room-radar.svg" alt="Візуалізація радара центру керування SAM" width="100%" />

## Швидкий старт

```sh
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
```

Запуск перевірок рівня екосистеми:

```sh
make fleet-audit
make test-ecosystem-audit
```

## Безпека та повноваження

SAM не обходить захист гілок, обов’язкові відгуки та перевірки статусу. Прийнятий запит auto-merge не вважається завершеним злиттям: перед фіксацією результату потрібно звірити віддалений стан pull request.

## Мапа проєкту

- [Архітектура](ARCHITECTURE.md)
- [Контракт merge gate](contracts/merge_gate.v1.json)
- [Control Center](control-center/)
- [Точка входу CLI](sam.py)
- [133 дії продуктивності](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Каталог Capability Forge](docs/CAPABILITY_FORGE_6448.md)

## Керівник проєкту

[ Ivan-VHS ](https://github.com/Ivan-VHS) · [Участь у розробці](CONTRIBUTING.md) · [Ліцензія](LICENSE)
