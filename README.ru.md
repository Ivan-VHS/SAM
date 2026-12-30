# SAM: локальный центр управления экосистемой

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** Проект входит в инженерный портфель с общей визуальной оболочкой; явная политика слияния SAM, правила одобрения и границы безопасности репозиториев остаются определяющими. [Стандарт портфельного бренда](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md).

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** Проекты портфеля используют общую визуальную оболочку; назначение, технические границы, зрелость и собственная идентичность каждого продукта остаются определяющими.

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** Проект входит в инженерный портфель с общей визуальной оболочкой; явная политика слияния SAM, правила одобрения и границы безопасности репозиториев остаются определяющими. [Стандарт портфельного бренда](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md).

**Полиглотная система политик и управления очередью слияния.**

[English](README.md) · [Українська](README.uk.md) · **Русский** · [简体中文](README.zh-CN.md)

## Возможности SAM

- Локальный Control Center для встроенных браузерных рабочих сред.
- Интерфейс командной строки для проверки, аудита и диагностики окружения.
- Инвентаризация, аудит и dry-run операции для группы репозиториев.
- Анализ workflow и политик на основе локальной конфигурации репозиториев.
- Структурированные отчёты для отслеживания состояния репозиториев и решений по поставке.

## Локальный режим

Запустите Control Center из корня репозитория:

~~~bash
python sam_app.py
~~~

По умолчанию SAM привязывается только к loopback-интерфейсу 127.0.0.1 на порту 4170 и может открыть локальный интерфейс в браузере. Центр управления не публикуется на удалённых сетевых интерфейсах.

Запуск без открытия браузера:

~~~bash
python sam_app.py ui --no-browser
~~~

## Команды CLI

SAM также предоставляет команды проверки и dry-run обслуживания:

~~~bash
python sam_app.py verify
python sam_app.py audit
python sam_app.py doctor
python sam_app.py fleet-list
python sam_app.py fleet-audit
python sam_app.py fleet-dry-run
~~~

Для проверки YAML-файлов workflow нужен PyYAML. Устанавливайте версию, указанную в диагностическом сообщении CLI, только если нужна эта необязательная операция.

## Безопасность и границы

Команды инвентаризации и dry-run показывают состояние и предлагаемые действия, но не означают, что репозитории уже изменены. Успешный аудит не заменяет проверку доказательств, разрешений или политики pull request. Локальный веб-сервер SAM доступен только через loopback.

## Структура проекта

- sam_app.py — точка входа локального Control Center.
- tools/samctl.py — CLI-плоскость управления.
- .github/ — конфигурация набора репозиториев и политики workflow.
- docs/ — архитектура и документация оператора.

## Документация

- [Обзор Control Center](CONTROL_CENTER.md)
- [Архитектура](ARCHITECTURE.md)
- [Начало работы](GETTING_STARTED.md)

## Участие и лицензия

- **Планирование маршрутов RVoid:** реестр провайдеров, сопоставление возможностей и модальностей, локальный режим по умолчанию, явное согласие на удалённые операции, проверенное доверие к удалённому узлу, бюджеты контекста/токенов и детерминированный выбор приоритетов. В Go и TypeScript есть исполняемые маршрутизаторы; канонический исходный код Reaper и фикстуры сохранены в neuro/reaper/.
- **Нативная плотная runtime-система:** реализация Pytyliki на C11 (Sokk / Above AL / Jumpju / Diogo / Ghostery / SELITOL) интегрирована с регрессионными тестами. Она поддерживает ограниченный dense feed-forward inference, опциональный один шаг SGD, пакетный inference, проверку политики приватности и валидацию метаданных федерации/кворума. Связанная memory arena предоставляет типизированные представления, проверяемые срезы, ограниченное выделение памяти и безопасную очистку.
- **Дескриптор Transformer:** контракт RVoid decoder-only Transformer v1 (RMSNorm, RoPE, GQA, SwiGLU) и оценщик параметров. Они проверяют архитектуру и метаданные артефактов, но не загружают веса и не выполняют Transformer inference.
- **Когнитивные операции и работа с доказательствами:** Rust реализует ограниченное извлечение числовых признаков, типизированную композицию, выводы на основе доказательств, прогноз модели как гипотезу и добавляемую ревизию на основе контрпримеров. Модуль Kontexa в Reaper добавляет Structural Shield, семантическую нарезку документов, граф контекста, проверку глоссария/чисел, детерминированные хронологии мотивов и эвристические сигналы ритма/просодии. Опциональный адаптер провайдера не вызывается автоматически и требует отдельного разрешённого host route. Ссылки Kaskad AXIOM и Vyunenko остаются явными исследовательскими спецификациями. K3-ETM-25 и K3-ETM-114 сохраняются только как исследовательские реестры и планы жизненного цикла; снимок на 2 850 стадий фиксирует ноль доказанных, реализованных или независимо проверенных моделей. NeuroC в Reaper импортируется как контракт данных только для чтения: inspect/plan/simulate, без execute mode, host dispatch или нейронной записи/стимуляции.
- **Реестр памяти:** Go и PostgreSQL хранят только непрозрачные ссылки на локальные payload, хеши, происхождение источника, назначение и срок действия. Доверенный локальный MemoryConsentVerifier должен проверить явную квитанцию согласия до сохранения. Отзыв/истечение срока создаёт tombstone и запрос на удаление payload; физическое удаление не заявляется до подтверждения доверенным локальным storage adapter.
- **Доменные политики:** фикстуры Reaper охватывают допуск нейронных функций в user mode DAK, рекомендации Pytyliki только для чтения, офлайн-аудиообработку VentuSample только через worker, локальные свидетельства устройств OPlague только для чтения и допуск метаданных Banka NeuroC (inspect/plan/simulate; без execute, нейронной записи и host dispatch).

### Запуск нативных neuro-тестов

~~~sh
bash scripts/test_neuro_native.sh
~~~

Полная матрица также запускает проверки C11, Go, Rust, TypeScript, SQL, когнитивных/документных/провайдерных тестов Kontexa, JSON Schema/provenance, зрелости K3 и фикстур Reaper neural/NeuroC в .github/workflows/polyglot-contracts.yml. Локальные проверки:

~~~sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
~~~

### Зрелость и границы безопасности

SAM не содержит обученных весов RVoid, токенизатора, исполняемого Transformer tensor runtime, GPU backend, мультимодальной foundation model или защищённого транспорта федеративного агрегирования весов. Код Pytyliki на C11 — ограниченная runtime-система плотной сети, а не Transformer. SELITOL проверяет только метаданные peers; Ghostery является шлюзом политики, а не песочницей ОС. Когнитивные термины Kaskad описывают вычислительные операции над типизированными данными и свидетельствами, а не человеческое сознание. Вызовы инструментов остаются предложениями и требуют отдельно предоставленного доверенного host adapter. Удалённый inference, телеметрия, постоянное хранение памяти и обучение отключены, пока явный версионированный контракт и доверенный адаптер не разрешат их.

## Ресурсы для новичков

- [Начало работы](GETTING_STARTED.ru.md)
- [Частые вопросы](FAQ.ru.md)

## Полнота инженерной организации репозитория
Карта приёмки проекта по шкале 0→100: [профиль инженерной полноты](docs/REPOSITORY_ENGINEERING_COMPLETENESS_V1.md). Машинный контракт путей и workflow: [repository-completeness.v1.json](repository-completeness.v1.json). Проверка запускается командой `python tools/verify_repository_completeness.py`.

<p align="center"><sub>Fail closed. Act once. Reconcile before claiming success.</sub></p>


## 6. 🧩 ЯЗЫКИ И ИНТЕГРАЦИОННЫЙ TOOLCHAIN

SAM использует **Reaper** как канонический язык читаемой политики через закреплённую upstream-версию runtime и включает **SAM Integration Language (SIL) v1** для декларативных интеграций. SIL компилируется в нормализованный JSON, не исполняет shell-команды и не хранит секреты.

```sh
python tools/samctl.py language info
python tools/samctl.py language install
python tools/samctl.py language verify
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

Администрирование проверяет реестр, показывает управляемые SAM checks/CLI, поддерживает предварительный просмотр вывода из эксплуатации и очищает только разрешённые каталоги generated-файлов.

```sh
python tools/samctl.py admin validate
python tools/samctl.py admin checks list
python tools/samctl.py admin cli list
python tools/samctl.py admin cleanup
```

Снятие записи — это изменение локального реестра с audit-записью, а не удаление workflow или реальных GitHub required checks. Очистка по умолчанию работает в режиме dry-run; GitHub branch protection не затрагивается. Подробности: [контракт языков и администрирования](docs/SAM_LANGUAGES_AND_ADMIN_V1.md), [SIL v1](docs/SIL_V1.md), [администрирование v1](docs/SAM_ADMINISTRATION_V1.md).
