# SAM: локальний центр керування екосистемою

<p align="center"><strong>Керувальний контур безпечного GitHub auto-merge на основі формальної політики.</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="Візуальна система та концепт панелі SAM" width="100%"></p>
<p align="center"><sub>Візуальна концепція, а не діюча оперативна панель.</sub></p>

## Про проєкт

SAM перевіряє право pull request на злиття, планує черги, зберігає ідемпотентні рішення та звіряє результати зі станом GitHub. Reaper залишається канонічним власником читабельної політики злиття.

## Можливості

- Fail-closed-перевірки рев’ю та обов’язкових статусних перевірок.
- Планування черги й аудитовані квитанції рішень.
- Звірка стану злиття на боці GitHub.
- Єдиний production-адаптер GitHub із мінімальними дозволами.

## Швидка перевірка

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## Межа безпеки

SAM надсилає запит на GitHub auto-merge, але не виконує негайне злиття й не обходить захист гілок, approvals або обов’язкові перевірки. Правила репозиторію й надалі забезпечує GitHub.

**Докладніше:** [Архітектура](ARCHITECTURE.md) · [Контракт merge gate](contracts/merge_gate.v1.json) · [Документація](docs/) · [Релізи](https://github.com/Ivan-VHS/SAM/releases) · [Ліцензія](LICENSE)
