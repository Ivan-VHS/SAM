# SAM: локальный центр управления экосистемой

<!-- README_LANGUAGE_SWITCHER -->
**Языки:** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->
> Карта проектов: [единый каталог проектов Ivan-VHS](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).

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

## Neuro-тесты и границы зрелости

Запуск нативных neuro-тестов:

```sh
bash scripts/test_neuro_native.sh
```

Полная матрица также проверяет C11, Go, Rust, TypeScript, SQL, Kontexa cognition/document/provider, JSON Schema и provenance, зрелость K3 и Reaper neural/NeuroC fixtures. Локальные проверки:

```sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
```

SAM не содержит обученных RVoid weights, tokenizer, исполняемого Transformer tensor runtime, GPU backend, multimodal foundation model или защищённого транспорта федеративной агрегации весов. C11-код Pytyliki — ограниченный dense-network runtime, а не Transformer. SELITOL проверяет только peer metadata; Ghostery является policy gate, а не OS sandbox. Когнитивные термины Kaskad описывают вычислительные операции над типизированными данными и свидетельствами, а не человеческое сознание. Вызовы инструментов остаются предложениями и требуют отдельного разрешённого trusted-host adapter. Remote inference, telemetry, долговременная память и training выключены, пока версионированный контракт и trusted adapter явно не разрешат их.

## Интеграция MEMENTO × Ynifed

SAM предоставляет общий мост контекста и решений, сохраняя владение каждого продукта:

- **MEMENTO** предоставляет типизированные RIFT-записи, lifecycle, локальные snapshots, историю и recovery.
- **Ynifed** предоставляет архив решений, граф репозиториев YNI, контракты YNQ/NQL, provenance свидетельств и результаты доказательств.
- **SAM** проверяет связи между записями контекста, решениями и общими свидетельствами; Control Center отображает зрелость возможностей и исходные контракты.

Открой [панель возможностей MEMENTO × Ynifed](control-center/index.html#integrations) или [архитектуру интеграции](docs/integrations/MEMENTO_YNIFED_BRIDGE.md). Контракт моста — [версионированный JSON](contracts/memento_ynifed_bridge.v1.json), Go conformance tests находятся в `cmd/mq-orchestrator/internal/knowledgebridge`.

Текущий Go bridge — чистый validator. Он пока не предоставляет аутентифицированные CRUD endpoints, удалённый peer transport, cloud sync, Z3 solver или persistence adapters для полноценных приложений MEMENTO и Ynifed. SAM memory ledger остаётся отдельным local-first metadata adapter и не хранит байты MEMENTO payload.

## Управление флотом репозиториев и консолидация приложений

SAM — каноническая control plane для флотилии Ivan-VHS. Каждый проект вызывает общий GitHub Actions contract, сохраняя собственные native build и test workflows.

```sh
python -m pip install PyYAML==6.0.2
python tools/samctl.py verify --repo ../Pytyliki
python tools/samctl.py audit --repo ../Reaper --format json
python tools/samctl.py fleet list
python tools/samctl.py fleet dry-run
```

Также доступны `make sam-verify`, `make sam-audit`, `make fleet-list` и `make fleet-dry`. Реальный запрос в очередь требует явного подтверждения: `python tools/samctl.py fleet request --confirm`.

Fleet adapter только запрашивает GitHub auto-merge. Он не выполняет немедленный merge, force-push, переписывание веток или обход защиты. PR должен иметь настроенный label `automerge`, целевую ветку из allow-list, Conventional Commit title, человеческое одобрение точного текущего head SHA, разрешённые review threads, успешный результат каждой проверки и соответствие SAM workflow contract. Fork PR и блокирующие labels по умолчанию отклоняются. Финальное решение о merge остаётся за GitHub и правилами репозитория.

Переиспользуемый workflow проверяет YAML-структуру и расхождения workflow, но не заменяет проектные сборки, тесты, sanitizers, native toolchains или release qualification.

## Портативное приложение и установка между репозиториями

SAM распространяется как **SAM Ecosystem App**: единое загружаемое source application с SAM control plane, локальным Control Center, workbench политики слияния и версионированными registration contracts для MEMENTO и Ynifed.

- [Standalone release workflow](.github/workflows/standalone-release.yml) собирает ZIP и TAR.GZ из точного source commit для тегов `sam-v*`.
- Установщик и manifest модулей: [distribution/standalone/](distribution/standalone/).
- Установка в существующий Git checkout: `python distribution/standalone/install.py --repo ../YourProject`.
- Регистрация модулей по умолчанию отключена. Установщик создаёт read-only reusable GitHub Actions workflow, закреплённый за проверенным SAM commit, и локальный registry `.sam/modules.v1.json`. Он не записывает credentials, не меняет настройки репозитория и не отправляет файлы.
- Локальный metadata ledger MEMENTO включён на стороне SAM; payload storage остаётся локальным и требует доверенного host adapter. Ynifed пока является integration contract, а не поставляемым runtime.

Локальное приложение запускается командой `python sam_app.py` и открывает Control Center только на loopback. Установка, проверка и границы зрелости описаны в [руководстве портативной поставки](distribution/standalone/README.md).

## Визуальная система и Native interop

SAM использует [палитру COMMERCIAL 66](design-system/COMMERCIAL_66_COLOR_SYSTEM_V1.md) и [машиночитаемые tokens](design-system/commercial-66.json). Целевой баланс: 60% нейтральных поверхностей, 25% структурного контраста, 10% основного акцента и 5% вспомогательных/статусных акцентов. Акцент SAM — Trust Blue (`#3975A8`). Состояния CI, review, queue и safety имеют отдельные цвета и текстовые labels.

Опциональный Native interop module: [ABI, сборка и проектные границы](modules/polyglot-native/README.md), [C ABI header](modules/polyglot-native/include/ivhs_polyglot.h), [smoke test](modules/polyglot-native/tests/polyglot_smoke.c).

## Аудит product core

[PRODUCT_CORE_AUDIT_V1.json](product-core/PRODUCT_CORE_AUDIT_V1.json) содержит выбранные основные модули, наблюдаемый статус реализации, исходные пути и productization gates. Это аудированный контракт отбора и интеграции; labels статуса не означают runtime- или release-верификацию.
