# SAM: локальний центр керування екосистемою

<!-- README_LANGUAGE_SWITCHER -->
**Мови:** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->
> Мапа проєктів: [єдиний каталог проєктів Ivan-VHS](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).

[English](README.md) · **Українська** · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

## Можливості SAM

- Локальний Control Center для вбудованих браузерних робочих середовищ.
- Інтерфейс командного рядка для перевірки, аудиту та діагностики середовища.
- Інвентаризація, аудит і dry-run операції для групи репозиторіїв.
- Аналіз workflow і політик на основі локальної конфігурації репозиторіїв.
- Структуровані звіти для відстеження стану репозиторіїв і рішень щодо постачання.

## Локальний режим

Запустіть Control Center з кореня репозиторію:

~~~bash
python sam_app.py
~~~

За замовчуванням SAM прив'язується лише до loopback-інтерфейсу 127.0.0.1 на порту 4170 і може відкрити локальний інтерфейс у браузері. Центр керування не публікується на віддалених мережевих інтерфейсах.

Запуск без відкриття браузера:

~~~bash
python sam_app.py ui --no-browser
~~~

## Команди CLI

SAM також надає команди перевірки та dry-run обслуговування:

~~~bash
python sam_app.py verify
python sam_app.py audit
python sam_app.py doctor
python sam_app.py fleet-list
python sam_app.py fleet-audit
python sam_app.py fleet-dry-run
~~~

Для перевірки YAML-файлів workflow потрібен PyYAML. Встановлюйте версію, зазначену в діагностичному повідомленні CLI, лише коли потрібна ця необов'язкова операція.

## Безпека та межі

Команди інвентаризації та dry-run повідомляють стан і пропоновані дії, але не означають, що репозиторії вже змінено. Успішний аудит не замінює перевірку доказів, дозволів або політики pull request. Локальний вебсервер SAM доступний лише через loopback.

## Структура проєкту

- sam_app.py — точка входу локального Control Center.
- tools/samctl.py — CLI-площина керування.
- .github/ — конфігурація набору репозиторіїв і політики workflow.
- docs/ — архітектура та документація оператора.

## Документація

- [Огляд Control Center](CONTROL_CENTER.md)
- [Архітектура](ARCHITECTURE.md)
- [Початок роботи](GETTING_STARTED.md)

## Участь і ліцензія

- **Планування маршрутів RVoid:** реєстр провайдерів, зіставлення можливостей і модальностей, локальний режим за замовчуванням, явна згода на віддалені операції, перевірена довіра до віддаленого вузла, бюджети контексту/токенів і детермінований вибір пріоритетів. У Go та TypeScript є виконувані маршрутизатори; канонічний вихідний код Reaper і фікстури збережені в neuro/reaper/.
- **Нативна щільна runtime-система:** реалізацію Pytyliki на C11 (Sokk / Above AL / Jumpju / Diogo / Ghostery / SELITOL) інтегровано з регресійними тестами. Вона підтримує обмежений dense feed-forward inference, необов’язковий один крок SGD, пакетний inference, перевірку політики приватності та валідацію метаданих федерації/кворуму. Пов’язана memory arena надає типізовані представлення, перевірювані зрізи, обмежене виділення пам’яті та безпечне очищення.
- **Дескриптор Transformer:** контракт RVoid decoder-only Transformer v1 (RMSNorm, RoPE, GQA, SwiGLU) та оцінювач параметрів. Вони перевіряють архітектуру й метадані артефактів, але не завантажують ваги та не виконують Transformer inference.
- **Когнітивні операції й робота з доказами:** Rust реалізує обмежене вилучення числових ознак, типізовану композицію, висновки на основі доказів, прогноз моделі як гіпотезу та додавану ревізію на основі контрприкладів. Модуль Kontexa у Reaper додає Structural Shield, семантичне подрібнення документів, граф контексту, перевірку глосарія/чисел, детерміновані хронології мотивів і евристичні сигнали ритму/просодії. Необов’язковий адаптер провайдера не викликається автоматично й потребує окремого дозволеного host route. Посилання Kaskad AXIOM і Vyunenko залишаються явними дослідницькими специфікаціями. K3-ETM-25 та K3-ETM-114 зберігаються лише як дослідницькі реєстри й плани життєвого циклу; знімок на 2 850 стадій фіксує нуль доведених, реалізованих або незалежно перевірених моделей. NeuroC у Reaper імпортується як контракт даних лише для читання: inspect/plan/simulate, без execute mode, host dispatch або нейронного запису/стимуляції.
- **Реєстр пам’яті:** Go та PostgreSQL зберігають лише непрозорі посилання на локальні payload, хеші, походження джерела, призначення та строк дії. Довірений локальний MemoryConsentVerifier має перевірити явну квитанцію згоди до збереження. Відкликання/закінчення строку створює tombstone і запит на видалення payload; фізичне видалення не заявляється до підтвердження довіреним локальним storage adapter.
- **Доменні політики:** фікстури Reaper охоплюють допуск нейронних функцій у user mode DAK, рекомендації Pytyliki лише для читання, офлайн-аудіообробку VentuSample лише через worker, локальні свідчення пристроїв OPlague лише для читання та допуск метаданих Banka NeuroC (inspect/plan/simulate; без execute, нейронного запису та host dispatch).

### Запуск нативних neuro-тестів

~~~sh
bash scripts/test_neuro_native.sh
~~~

Повна матриця також запускає перевірки C11, Go, Rust, TypeScript, SQL, когнітивних/документних/провайдерних тестів Kontexa, JSON Schema/provenance, зрілості K3 і фікстур Reaper neural/NeuroC у .github/workflows/polyglot-contracts.yml. Локальні перевірки:

~~~sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
~~~

### Зрілість і межі безпеки

SAM не містить навчених ваг RVoid, токенізатора, виконуваного Transformer tensor runtime, GPU backend, мультимодальної foundation model або захищеного транспорту федеративного агрегування ваг. Код Pytyliki на C11 — обмежена runtime-система щільної мережі, а не Transformer. SELITOL перевіряє лише метадані peers; Ghostery є шлюзом політики, а не пісочницею ОС. Когнітивні терміни Kaskad описують обчислювальні операції над типізованими даними та свідченнями, а не людську свідомість. Виклики інструментів залишаються пропозиціями й потребують окремо наданого довіреного host adapter. Віддалений inference, телеметрія, постійне зберігання пам’яті та навчання вимкнені, доки явний версіонований контракт і довірений адаптер не дозволять їх.

## Ресурси для початківців

- [Початок роботи](GETTING_STARTED.uk.md)
- [Поширені запитання](FAQ.uk.md)

## Повнота інженерної організації репозиторію
Карта приймання проєкту за шкалою 0→100: [профіль інженерної повноти](docs/REPOSITORY_ENGINEERING_COMPLETENESS_V1.md). Машинний контракт шляхів і workflow: [repository-completeness.v1.json](repository-completeness.v1.json). Перевірка запускається командою `python tools/verify_repository_completeness.py`.

## Neuro-тести та межі зрілості

Запуск нативних neuro-тестів:

```sh
bash scripts/test_neuro_native.sh
```

Повна матриця також перевіряє C11, Go, Rust, TypeScript, SQL, Kontexa cognition/document/provider, JSON Schema і provenance, зрілість K3 та Reaper neural/NeuroC fixtures. Локальні перевірки:

```sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
```

SAM не містить навчених RVoid weights, tokenizer, виконуваного Transformer tensor runtime, GPU backend, multimodal foundation model або захищеного транспорту федеративного агрегування ваг. C11-код Pytyliki — обмежений dense-network runtime, а не Transformer. SELITOL перевіряє лише peer metadata; Ghostery є policy gate, а не OS sandbox. Когнітивні терміни Kaskad описують обчислювальні операції над типізованими даними й свідченнями, а не людську свідомість. Виклики інструментів залишаються пропозиціями та потребують окремо наданого trusted-host adapter. Remote inference, telemetry, довготривала пам'ять і training вимкнені, доки версіонований контракт і trusted adapter явно не дозволять їх.

## Інтеграція MEMENTO × Ynifed

SAM надає спільний міст контексту та рішень, зберігаючи межі власності продуктів:

- **MEMENTO** надає типізовані RIFT-записи, lifecycle, локальні snapshots, історію та recovery.
- **Ynifed** надає архів рішень, граф репозиторіїв YNI, контракти YNQ/NQL, provenance свідчень і результати доведень.
- **SAM** перевіряє зв'язки між записами контексту, рішеннями та спільними свідченнями; Control Center показує зрілість можливостей і вихідні контракти.

Відкрий [панель можливостей MEMENTO × Ynifed](control-center/index.html#integrations) або [архітектуру інтеграції](docs/integrations/MEMENTO_YNIFED_BRIDGE.md). Контракт мосту — [версійований JSON](contracts/memento_ynifed_bridge.v1.json), Go conformance tests розташовані в `cmd/mq-orchestrator/internal/knowledgebridge`.

Поточний Go bridge є чистим validator. Він ще не надає автентифіковані CRUD endpoints, віддалений peer transport, cloud sync, Z3 solver або persistence adapters для повних застосунків MEMENTO та Ynifed. SAM memory ledger залишається окремим local-first metadata adapter і не зберігає байти MEMENTO payload.

## Керування флотом репозиторіїв і консолідація застосунків

SAM — канонічна control plane для флоту репозиторіїв Ivan-VHS. Кожен проєкт викликає спільний GitHub Actions contract, зберігаючи власні native build і test workflows.

```sh
python -m pip install PyYAML==6.0.2
python tools/samctl.py verify --repo ../Pytyliki
python tools/samctl.py audit --repo ../Reaper --format json
python tools/samctl.py fleet list
python tools/samctl.py fleet dry-run
```

Також доступні `make sam-verify`, `make sam-audit`, `make fleet-list` і `make fleet-dry`. Реальний запит до черги потребує явного підтвердження: `python tools/samctl.py fleet request --confirm`.

Fleet adapter лише запитує GitHub auto-merge. Він не виконує негайний merge, force-push, переписування гілок або обхід захисту. PR має містити налаштований label `automerge`, цільову гілку з allow-list, Conventional Commit title, людське схвалення точного поточного head SHA, закриті review threads, успішний результат кожної перевірки та відповідність SAM workflow contract. Fork PR і блокувальні labels за замовчуванням відхиляються. Остаточне рішення про merge залишається за GitHub і правилами репозиторію.

Повторно використовуваний workflow перевіряє структуру YAML і дрейф workflow, але не замінює проєктні build, test, sanitizers, native toolchains або release qualification.

## Портативний застосунок і встановлення між репозиторіями

SAM поширюється як **SAM Ecosystem App**: один завантажуваний source application із SAM control plane, локальним Control Center, workbench політики злиття та версіонованими registration contracts для MEMENTO і Ynifed.

- [Standalone release workflow](.github/workflows/standalone-release.yml) створює ZIP і TAR.GZ з точного source commit для тегів `sam-v*`.
- Інсталятор і manifest модулів: [distribution/standalone/](distribution/standalone/).
- Встановлення в наявний Git checkout: `python distribution/standalone/install.py --repo ../YourProject`.
- Реєстрація модулів типово вимкнена. Інсталятор створює read-only reusable GitHub Actions workflow, закріплений за перевіреним SAM commit, і локальний registry `.sam/modules.v1.json`. Він не записує credentials, не змінює налаштування репозиторію та не надсилає файли.
- Локальний metadata ledger MEMENTO включений на боці SAM; payload storage залишається локальним і потребує довіреного host adapter. Ynifed поки є integration contract, а не runtime у складі пакета.

Локальний застосунок запускається командою `python sam_app.py` і відкриває Control Center лише на loopback. Інсталяція, перевірка й межі зрілості описані в [посібнику портативного постачання](distribution/standalone/README.md).

## Візуальна система та Native interop

SAM використовує [палітру COMMERCIAL 66](design-system/COMMERCIAL_66_COLOR_SYSTEM_V1.md) і [машиночитані tokens](design-system/commercial-66.json). Цільовий баланс: 60% нейтральних поверхонь, 25% структурного контрасту, 10% основного акценту й 5% допоміжних/статусних акцентів. Акцент SAM — Trust Blue (`#3975A8`). Стани CI, review, queue і safety мають окремі кольори й текстові labels.

Опційний Native interop module: [ABI, збирання та межі проєкту](modules/polyglot-native/README.md), [C ABI header](modules/polyglot-native/include/ivhs_polyglot.h), [smoke test](modules/polyglot-native/tests/polyglot_smoke.c).

## Аудит product core

[PRODUCT_CORE_AUDIT_V1.json](product-core/PRODUCT_CORE_AUDIT_V1.json) містить відібрані основні модулі, спостережуваний стан реалізації, шляхи вихідного коду та productization gates. Це перевірений контракт відбору й інтеграції; статуси не означають runtime- або release-верифікацію.
