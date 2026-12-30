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

<p align="center"><sub>Fail closed. Act once. Reconcile before claiming success.</sub></p>


## 6. 🧩 МОВИ ТА ІНТЕГРАЦІЙНИЙ TOOLCHAIN

SAM використовує **Reaper** як канонічну мову читабельної політики через закріплений upstream runtime та містить **SAM Integration Language (SIL) v1** для декларативних інтеграцій. SIL компілюється в нормалізований JSON, не виконує shell-команди й не зберігає секрети.

```sh
python tools/samctl.py language info
python tools/samctl.py language install
python tools/samctl.py language verify
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

Адміністрування перевіряє реєстр, показує керовані SAM checks/CLI, дозволяє попередній перегляд виведення з експлуатації та очищує лише дозволені каталоги generated-файлів. Зняття запису змінює лише локальні метадані й не видаляє GitHub workflow, branch protection або справжні required checks. Очищення за замовчуванням працює в dry-run.

Деталі: [контракт мов та адміністрування](docs/SAM_LANGUAGES_AND_ADMIN_V1.md), [SIL v1](docs/SIL_V1.md), [адміністрування v1](docs/SAM_ADMINISTRATION_V1.md).
