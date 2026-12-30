# SAM — SAFE AUTO-MERGE

<p align="center"><strong>POLICY-FIRST GITHUB DELIVERY / ЗАЩИЩЁННОЕ ИСПОЛНЕНИЕ</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · POLICY-FIRST DELIVERY CONTROL</sub></p>

## 1. 🜏 ОНТОЛОГИЧЕСКИЙ КОНТРАКТ

SAM — защищённая контрольная плоскость GitHub delivery: она оценивает готовность pull request, планирует очереди слияния, фиксирует решения и согласует удалённое состояние, не забирая полномочия у branch protection GitHub.

## 2. ⚔️ ДЕКЛАРАЦИЯ СУВЕРЕНИТЕТА

Policy engine и логика очереди доступны для локального анализа, но реальное выполнение зависит от GitHub API и прав репозитория. Проект не является офлайн-сервисом слияния и не обходит ревью, проверки, branch protection или авторизацию аккаунта.

## 3. 🩸 СПЕЦИФИКАЦИЯ КРОВАВОГО ПАКТА

- Fail closed, если обязательные ревью/CI-свидетельства отсутствуют или устарели.
- Не считать принятый запрос завершённым слиянием.
- Применять idempotency boundary к операциям с побочным эффектом.
- Сохранять квитанции решений и свидетельства reconciliation.
- Branch protection GitHub остаётся авторитетной.

## 4. 🔮 ДОРОЖНАЯ КАРТА СТАДИИ Ω

Сейчас: policy gate, планирование merge queue, один защищённый GitHub actuator и сверка удалённого состояния. Далее: более строгие квитанции решений, обзор политик между репозиториями и наблюдаемость очереди. Ω: проверяемый журнал от оценки политики до подтверждённого состояния GitHub; без обходов и тихих слияний.

## 5. ⚙️ ЦЕПОЧКА САМООБРАЗОВАНИЯ

SAM потребляет policy/impact-контракты Reaper и вызывает настроенную интеграцию GitHub. Документированный audit запускается через Make; self-hosting-компилятор или бинарник без зависимостей не заявляется.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## 6. 🛡️ МАТРИЦА МОДЕЛИ УГРОЗ

| Поверхность угрозы | Контроль / реакция | Граница |
|---|---|---|
Отсутствующие/устаревшие ревью или CI-свидетельства,Fail closed; фиксировать точный blocker.,Не выводить одобрение из отсутствующих данных.,Повторная доставка / retry,Использовать idempotency keys и квитанции действий.,Exactly-once нельзя предполагать без подтверждения хоста.,Запрос auto-merge принят, но ожидает,Сверять состояние pull request с GitHub.,Принятый API-запрос не является завершённым слиянием.,Обход привилегий или branch rules,Минимальные разрешения; защита GitHub остаётся включённой.,SAM не обходит обязательные approvals и checks.

## 7. 📐 ВЕКТОРЫ СООТВЕТСТВИЯ

Запускайте fleet audit и ecosystem tests, затем проверяйте CI для соответствующего commit. Перед записью тестируйте allow/deny и reconciliation на fixture.

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

Команды задают маршрут проверки, а не универсальный процент прохождения. CI проверяйте для точного commit.

## 8. 🗣️ ДИАЛЕКТ ОШИБОК

Сохраняйте решение политики, номер/ревизию PR, base/head, свидетельства checks/reviews, ответ GitHub API и результат reconciliation. Стабильные коды используются только там, где их определяет реализация.

Сохраняйте результат политики, ревизию pull request, свидетельства проверок/ревью, ответ GitHub и состояние reconciliation. Различайте blocked, pending, rejected и merged.

## 9. 🧬 АЛГЕБРА ABI / ТИПОВ

`contracts/merge_gate.v1.json` определяет контракт merge gate. Reaper владеет читаемой политикой и анализом влияния; SAM отвечает за защищённое исполнение, очередь и reconciliation. GitHub остаётся источником истины для branch rules и финального состояния.

## 10. ⏳ ВРЕМЕННОЙ ЯКОРЬ

- Anchor date: **2026-12-28**
- Baseline commit: `292b83dc0822d9a6777327855a698127624fe8cb6303e8b40b0a4eb1e4cb3fff`
- Git tree object: `6cc48bb08b37a43d0c6adcbf677a809ad1e4f79ffe9ae06c68827036ead186cc`

Commit и Git tree ID фиксируют точный базовый снимок; это нативные Git ID, а не выдуманный SHA-3 digest или заявление о подписанном релизе.

## 11. 🎭 ЭСТЕТИЧЕСКИЙ АРХЕТИП

Dark Architect / Command Rail: чёрно-графитовая поверхность, строгая статусная типографика, узкие сигнальные цвета, таблицы свидетельств и ясное разделение planned/requested/pending/blocked/merged.

## 12. 🔄 СИМБИОЗ ЭКОСИСТЕМЫ

Reaper предоставляет политику и анализ влияния. SAM превращает авторизованные решения в запросы GitHub. Контракт экосистемы не передаёт права на репозитории и не отменяет правила GitHub.

## 13. 🪦 КЛАДБИЩЕ АНТИПАТТЕРНОВ

Никакого обхода прямого merge. Никаких выдуманных approvals. HTTP success не означает merge completion. Никаких секретов в коде. Никаких повторов без idempotency. Не заявлять, что каждое адресуемое действие включено для любого репозитория.

## 14. 📜 ЛИЦЕНЗИЯ КАК ЗАВЕТ

Apache License 2.0. Сохраняйте LICENSE, NOTICE и сторонние уведомления. README не добавляет ограничений сверх фактической лицензии.

## 15. ✍️ АВТОРСКАЯ ПОДПИСЬ

Владелец репозитория / maintainer handle: `Ivan-VHS`. Персональный GPG fingerprint не заявляется; подписи проверяйте по метаданным GitHub.

**Maintainer seal:** Ivan-VHS · SAM · Sovereign Edition 2027

---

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
