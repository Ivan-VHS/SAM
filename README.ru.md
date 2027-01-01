<div align="center">
<img src="docs/uiux/hero.svg" alt="Визуальная концепция центра доставки SAM" width="100%" />

# SAM — центр управления доставкой GitHub

**Контур управления политиками, доказательствами pull request, очередями слияния и защищённым auto-merge.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Доставка pull request" />
<img src="https://img.shields.io/badge/Policy-fail--closed-f0c94a?style=for-the-badge" alt="Политика fail-closed" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI и Control Center" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="Четыре языка" />
</div>

SAM объединяет локальный Control Center и CLI вокруг общего ядра политик, планирования очередей, аудита и сверки. Система проверяет наличие обязательных доказательств для pull request, записывает решение и проверяет удалённое состояние GitHub после действия. Цель — предсказуемая доставка с проверяемой историей, а не обход правил репозитория.

## Возможности доставки

- **Fail-closed допуск:** требовать актуальные отзывы и статус-проверки до допуска pull request.
- **Планирование очередей:** организовывать подходящие pull request в проверяемые планы очереди слияния.
- **Квитанции решений:** сохранять идемпотентные решения и доказательства для последующего анализа.
- **Защищённый auto-merge:** запрашивать GitHub auto-merge через один контролируемый исполнитель.
- **Удалённая сверка:** отличать принятый запрос от фактически слитого pull request.
- **Общее ядро политик:** использовать один путь принятия решений в локальном Control Center и CLI.
- **Операции с репозиториями:** применять документированные контракты политик и каталог действий.

## Путь принятия решения

Получить состояние PR → проверить доказательства → оценить политику → спланировать очередь → запросить разрешённое действие → сверить удалённое состояние.

<img src="ui/sam-control-room-radar.svg" alt="Визуализация радара центра управления SAM" width="100%" />

## Быстрый старт

```sh
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
```

Запуск проверок уровня экосистемы:

```sh
make fleet-audit
make test-ecosystem-audit
```

## Безопасность и полномочия

SAM не обходит защиту веток, обязательные отзывы и статус-проверки. Принятый запрос auto-merge не считается завершённым слиянием: перед фиксацией результата необходимо сверить удалённое состояние pull request.

## Карта проекта

- [Архитектура](ARCHITECTURE.md)
- [Контракт merge gate](contracts/merge_gate.v1.json)
- [Control Center](control-center/)
- [Ядро приложения Reaper](reaper/application_core.rpr)
- [133 действия продуктивности](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Каталог Capability Forge](docs/CAPABILITY_FORGE_6448.md)

## Ведущий проекта

[ Ivan-VHS ](https://github.com/Ivan-VHS) · [Участие в разработке](CONTRIBUTING.md) · [Лицензия](LICENSE)
