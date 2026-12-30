# SAM — SAFE AUTO-MERGE

<p align="center"><strong>POLICY-FIRST GITHUB DELIVERY / ЗАХИЩЕНЕ ВИКОНАННЯ</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · POLICY-FIRST DELIVERY CONTROL</sub></p>

## 1. 🜏 ОНТОЛОГІЧНИЙ КОНТРАКТ

SAM — захищена контрольна площина доставки GitHub: вона оцінює готовність pull request, планує черги злиття, фіксує рішення та звіряє віддалений стан, не забираючи повноваження в branch protection GitHub.

## 2. ⚔️ ДЕКЛАРАЦІЯ СУВЕРЕНІТЕТУ

Policy engine і логіка черги доступні для локального аналізу, але реальне виконання залежить від GitHub API та прав репозиторію. Проєкт не є офлайн-сервісом злиття й не обходить рев'ю, перевірки, branch protection або авторизацію акаунта.

## 3. 🩸 СПЕЦИФІКАЦІЯ КРИВАВОГО ПАКТУ

- Fail closed, якщо докази обов'язкового рев'ю/CI відсутні чи застарілі.
- Не вважати прийнятий запит завершеним злиттям.
- Застосовувати idempotency boundary до операцій із побічним ефектом.
- Зберігати квитанції рішень і докази reconciliation.
- Branch protection GitHub залишається авторитетним.

## 4. 🔮 ДОРОЖНЯ КАРТА СТАДІЇ Ω

Зараз: policy gate, планування merge queue, один захищений GitHub actuator і звірка віддаленого стану. Далі: суворіші квитанції рішень, огляд політик між репозиторіями та спостережуваність черги. Ω: перевірюваний журнал від оцінки політики до підтвердженого стану GitHub; без обходів і тихих злиттів.

## 5. ⚙️ ЛАНЦЮГ САМОЗАПУСКУ

SAM споживає policy/impact-контракти Reaper й викликає налаштовану інтеграцію GitHub. Задокументований audit запускається через Make; self-hosting-компілятор або бінарник без залежностей не заявляється.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## 6. 🛡️ МАТРИЦЯ МОДЕЛІ ЗАГРОЗ

| Поверхня загрози | Контроль / реакція | Межа |
|---|---|---|
Відсутні/застарілі рев'ю чи CI докази,Fail closed; фіксувати точний blocker.,Не виводити схвалення з відсутніх даних.,Повторна доставка / retry,Використовувати idempotency keys і квитанції дій.,Exactly-once семантику не можна припускати без підтвердження хоста.,Запит auto-merge прийнято, але очікує,Звіряти стан pull request із GitHub.,Прийнятий API-запит не є завершеним злиттям.,Обхід привілеїв або branch rules,Мінімальні дозволи; захист GitHub залишається ввімкненим.,SAM не обходить обов'язкові approvals чи checks.

## 7. 📐 ВЕКТОРИ ВІДПОВІДНОСТІ

Запускайте fleet audit та ecosystem tests, потім перевіряйте CI для відповідного commit. Перед записом тестуйте allow/deny та reconciliation на fixture.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

Команди визначають маршрут перевірки, а не універсальний відсоток проходження. CI перевіряйте для точного commit.

## 8. 🗣️ ДІАЛЕКТ ПОМИЛОК

Зберігайте рішення політики, номер/ревізію PR, base/head, докази checks/reviews, відповідь API GitHub і результат reconciliation. Стабільні коди використовуються лише там, де їх визначено реалізацією.

Зберігайте результат політики, ревізію pull request, докази перевірок/рев'ю, відповідь GitHub і стан reconciliation. Розрізняйте blocked, pending, rejected та merged.

## 9. 🧬 АЛГЕБРА ABI / ТИПІВ

`contracts/merge_gate.v1.json` визначає контракт merge gate. Reaper володіє читабельною політикою та аналізом впливу; SAM відповідає за захищене виконання, чергу й reconciliation. GitHub залишається джерелом істини для branch rules і фінального стану.

## 10. ⏳ ЧАСОВИЙ ЯКІР

- Anchor date: **2026-12-28**
- Baseline commit: `292b83dc0822d9a6777327855a698127624fe8cb6303e8b40b0a4eb1e4cb3fff`
- Git tree object: `6cc48bb08b37a43d0c6adcbf677a809ad1e4f79ffe9ae06c68827036ead186cc`

Commit і Git tree ID фіксують точний базовий знімок; це нативні Git ID, а не вигаданий SHA-3 digest чи заява про підписаний реліз.

## 11. 🎭 ЕСТЕТИЧНИЙ АРХЕТИП

Dark Architect / Command Rail: чорна графітова поверхня, сувора типографіка статусів, вузькі сигнальні кольори, таблиці доказів і чітке розділення planned/requested/pending/blocked/merged.

## 12. 🔄 СИМБІОЗ ЕКОСИСТЕМИ

Reaper надає політику й аналіз впливу. SAM перетворює авторизовані рішення на запити GitHub. Контракт екосистеми не передає право власності на репозиторії й не скасовує правила GitHub.

## 13. 🪦 КЛАДОВИЩЕ АНТИПАТЕРНІВ

Жодного обходу прямого злиття. Жодних вигаданих approvals. HTTP success не означає merge completion. Жодних секретів у коді. Жодних повторів без idempotency. Не заявляти, що кожна адресна дія ввімкнена для кожного репозиторію.

## 14. 📜 ЛІЦЕНЗІЯ ЯК ЗАВІТ

Apache License 2.0. Зберігайте LICENSE, NOTICE і сторонні повідомлення. README не додає обмежень понад фактичну ліцензію.

## 15. ✍️ АВТОРСЬКИЙ ПІДПИС

Власник репозиторію / maintainer handle: `Ivan-VHS`. Персональний GPG fingerprint не заявляється; підписи перевіряйте через метадані GitHub.

**Maintainer seal:** Ivan-VHS · SAM · Sovereign Edition 2027

---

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
