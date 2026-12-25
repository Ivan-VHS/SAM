# SAM — Safe Auto-Merge

<!-- README_LANGUAGE_SWITCHER -->
**Языки:** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->
> Карта проектов: [единый каталог проектов Ivan-VHS](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** Проект входит в инженерный портфель с общей визуальной оболочкой; явная политика слияния SAM, правила одобрения и границы безопасности репозиториев остаются определяющими. [Стандарт портфельного бренда](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md).

**Полиглотная система политик и управления очередью слияния.**

SAM координирует проверку допустимости pull request, предварительное планирование очереди и auto-merge на уровне репозитория. Единый контракт политики отражён на C#, TypeScript, Go, Rust, Kotlin, Swift, PHP, SQL, Bash, Lua, Zig, Haskell, Erlang и Reaper. Malbolge сохранён как артефакт эзотерического языка и не используется для production-выполнения политики.

## Модель работы

- **Reaper** — канонический читаемый контракт политики.
- **GitHub / Bash adapter** выполняет реальные запросы к репозиториям и запрашивает GitHub auto-merge через gh. Он никогда не вызывает немедленную команду слияния.
- **Языковые адаптеры** реализуют одно и то же решение о допустимости и тестируются независимо.
- **Go / Rust / TypeScript** реализуют примитивы планирования очереди и графа затронутых зависимостей.
- **SQL** хранит цели репозиториев и попытки слияния с ограничениями идемпотентности и аудита.
- **Malbolge** имеет только архивное/образовательное назначение и не загружается worker слияния.

Языки представляют взаимодополняющие поверхности реализации, а не пятнадцать конкурирующих контроллеров слияния. Только GitHub adapter имеет сетевые побочные эффекты.

## Канонический шлюз слияния

PR может попасть в очередь только при выполнении всех условий:

1. PR открыт и не является draft.
2. Заголовок соответствует формату Conventional Commits, принятому SAM.
3. Обязательные CI-проверки присутствуют и завершились успешно.
4. Достигнуто требуемое число одобрений людей (по умолчанию — одно).
5. Ветки обсуждений review разрешены.
6. PR явно согласился на auto-merge.
7. Нет блокирующей метки.
8. GitHub принимает запрос по правилам репозитория и политике очереди слияния.

Fleet adapter работает по принципу fail-closed, если данные review или проверок отсутствуют, ожидают завершения, завершились ошибкой, отменены, пропущены или неоднозначны. Он запрашивает **auto-merge**; окончательное слияние выполняет GitHub только после прохождения требований репозитория.

## Настройки репозитория (проверенные)

Текущие настройки репозитория Ivan-VHS/SAM сообщают:

| Настройка | Текущее значение |
|---|---|
| GitHub auto-merge | Включён |
| Merge commit | Разрешён |
| Squash merge | Разрешён |
| Rebase merge | Разрешён |
| Update branch | Разрешён |
| Флаг защиты main | false |
| Активный ruleset репозитория | SAM, для всех веток |
| Правила в этом ruleset | Отсутствуют |
| Ограничение non-fast-forward | Не настроено |

Поскольку main не защищена, а активный ruleset не содержит правила non_fast_forward, GitHub в настоящее время разрешает force-push. Политика Reaper в SAM теперь отражает такое же разрешение. Этот проект и fleet auto-merge worker не выполняют force-push.

Force-push — это разрешение репозитория, а не стратегия слияния. Он заменяет историю ветки и должен применяться осознанно. Для auto-merge force-push не требуется; auto-merge не обходит проверки и review.

## Структура языковых реализаций

| Язык | Поверхность реализации | Проверка |
|---|---|---|
| C# | Классификация риска и шлюз слияния | Контрактные тесты консоли .NET 8 |
| TypeScript | Решение шлюза и предварительный план очереди | Компиляция TypeScript + тесты Node |
| Go | Шлюз очереди и пакетное разделение | go test |
| Rust | Решение шлюза и обратный граф зависимостей | cargo test |
| Kotlin | Машина состояний PR и шлюз | Kotlin/JVM contract runner |
| Swift | Оценщик ruleset и политики очереди | swiftc contract runner |
| PHP | Арбитр допустимости webhook | PHP CLI contract test |
| SQL | Схема PostgreSQL для целей и попыток слияния | PostgreSQL schema smoke test |
| Bash | Fleet auto-merge adapter для GitHub CLI | Проверка синтаксиса shell и dry-run |
| Lua | Ограниченный token-bucket rate limiter | Lua unit test |
| Zig | Планировщик спекулятивных слотов фиксированной ёмкости | zig test |
| Haskell | Чистый предикат шлюза очереди | GHC contract runner |
| Erlang | Изолированный worker слота слияния | erlc + EUnit |
| Malbolge | Архивный sentinel-файл | Статическая проверка кодировки; CI его не выполняет |
| Reaper | Канонический контракт политики | Reaper reference CLI --check |

## Быстрый старт

Запустите тесты для toolchain, доступных на текущем компьютере:

~~~sh
make test-go
make test-rust
make test-ts
make test-csharp
make test-php
make test-sql
make test-bash
make test-lua
make test-zig
make test-haskell
make test-erlang
make test-swift
make test-kotlin
~~~

Пробный запуск для настроенного набора репозиториев требует gh, jq и аутентифицированного доступа GitHub:

~~~sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
~~~

После установки пакета Reaper проверьте политику:

~~~sh
python -m reaper --check policy/merge_queue_policy.rpr
~~~

## Конфигурация

- .github/federation-repos.json — явный allow-list репозиториев, которые SAM может проверять.
- policy/merge_queue_policy.rpr — каноническая политика очереди и force-push.
- contracts/merge_gate.v1.json — константы политики и общие тестовые случаи для языков.
- sql/merge_queue_schema.sql — состояние целей и идемпотентные квитанции попыток слияния.

SAM не принимает имена репозиториев, способы слияния или целевые ветки из недоверенного текста PR. Внешние действия требуют явно настроенного репозитория и успешной оценки политики.

## Границы безопасности

- Fleet script никогда не использует gh pr merge без --auto.
- Он не добавляет метки обхода и не отключает правила репозитория.
- Он не выполняет force-push, не удаляет ветки, не переписывает теги и не меняет защиту веток.
- Перед запросом auto-merge требуется человеческое одобрение и непустой набор успешных проверок.
- Отсутствующие учётные данные, некорректная конфигурация, ошибка API, отсутствие набора проверок или неоднозначное состояние означают отказ/пропуск, а не разрешение.
- Malbolge не исполняется CI; это изолированный исходный артефакт.

## Neuro control plane: RVoid и интеграция портфеля

SAM интегрирует собственные наработки RVoid/Reaper, Pytyliki, DAK, Kaskad, VentuSample, OPlague и ограничения local-first архитектуры MEMENTO. Полная карта внедрения находится в [NEURO_INTEGRATION_MAP.md](neuro/docs/NEURO_INTEGRATION_MAP.md); происхождение скопированного исходного кода и лицензионные границы описаны в [UPSTREAM_COMPONENTS.md](neuro/UPSTREAM_COMPONENTS.md), а точные ссылки на исходные blob закреплены в [UPSTREAM_MANIFEST.json](neuro/UPSTREAM_MANIFEST.json).

### Реализованные поверхности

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
