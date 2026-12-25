# SAM — Safe Auto-Merge

<p align="center"><strong>Управляющий контур безопасного GitHub auto-merge на основе формальной политики.</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="Визуальная система и концепт панели SAM" width="100%"></p>
<p align="center"><sub>Визуальный концепт, а не действующая оперативная панель.</sub></p>

## О проекте

SAM проверяет право pull request на слияние, планирует очереди, сохраняет идемпотентные решения и сверяет результаты с состоянием GitHub. Reaper остаётся каноническим владельцем читаемой политики слияния.

## Возможности

- Fail-closed-проверки ревью и обязательных статусных проверок.
- Планирование очереди и аудируемые квитанции решений.
- Сверка состояния слияния на стороне GitHub.
- Единый production-адаптер GitHub с минимальными разрешениями.

## Быстрая проверка

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## Граница безопасности

SAM отправляет запрос на GitHub auto-merge, но не выполняет немедленное слияние и не обходит защиту веток, approvals или обязательные проверки. Правила репозитория продолжает обеспечивать GitHub.

**Подробнее:** [Архитектура](ARCHITECTURE.md) · [Контракт merge gate](contracts/merge_gate.v1.json) · [Документация](docs/) · [Релизы](https://github.com/Ivan-VHS/SAM/releases) · [Лицензия](LICENSE)
