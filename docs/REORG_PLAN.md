## Практическое руководство по реорганизации

Полная практическая редакция (38 706 символов): [REPOSITORY_TREE_IMPLEMENTATION_GUIDE_RU.md](REPOSITORY_TREE_IMPLEMENTATION_GUIDE_RU.md). Нормативным источником экосистемы остаётся [стандарт DAK](https://github.com/Ivan-VHS/DAK/blob/main/docs/REPOSITORY_STRUCTURE_STANDARD.md); этот документ — руководство по действиям и безопасной миграции.

# План реорганизации репозитория SAM
Дата инвентаризации: 18 декабря 2026 года
Нормативная основа: docs/REPOSITORY_STRUCTURE_PROFILE.md и общий стандарт Ivan-VHS.

## 1. Снимок дерева

Recursive Git tree содержит 232 записи, 17 отслеживаемых файлов находятся непосредственно в корне. Основные области: neuro/ (106), src/ (37), docs/ (10), cmd/ (8), scripts/ (6), sql/ (4), а также contracts/, policy/, tools/, control-center/, design-system/, lua/ и site/. В корне есть Makefile и локализованные README.

На момент аудита отсутствовали .gitignore, .gitattributes и .editorconfig. Этот PR добавляет их консервативные варианты. Перед первым применением ignore-правил следует проверить, не попали ли текущие source/data файлы под новые маски; новые правила не удаляют уже отслеживаемые файлы.

## 2. Целевая карта ответственности

- cmd/ — command entrypoints и внешние developer/user command names.
- neuro/ — нейродомен и его внутренняя реализация.
- src/ — общий runtime/application код, если он реально совместно используется.
- contracts/ — стабильные интерфейсы между подсистемами и интеграциями.
- policy/ — нормативные правила и машинные policy definitions.
- sql/ — структура данных, SQL contracts и migrations.
- control-center/ — управляющая/административная поверхность, проверить её реальные зависимости.
- tools/ и scripts/ — воспроизводимые инженерные средства, не production runtime автоматически.
- docs/ — документация и навигация.
- .github/workflows/ — автоматические проверки.

Не сливать нейро-логику, policy, SQL и команды по принципу «всё в src». Эти области имеют разные contract и verification needs.

## 3. Приоритет №1 — карта команд и тестов

1. Из Makefile выписать все public targets и их фактические команды.
2. Проверить cmd/ entrypoints, названия бинарников и shell/script consumers.
3. Поискать test commands внутри workflows, Makefile, tools/ и language-specific manifests.
4. Установить, где реально находятся тесты и fixtures; если они встроены в доменные каталоги, документировать это, не создавая параллельный пустой tests/.
5. Сопоставить contracts/ и policy/ с producers/consumers и SQL схемами.
6. Проверить локальные README и site/ ссылки.

## 4. План безопасной миграции

- Волна A: зафиксировать baseline Makefile targets, CI jobs и command entrypoints.
- Волна B: построить зависимости cmd → contracts/policy → neuro/src → sql/integrations.
- Волна C: классифицировать root files и крупные директории по KEEP/MOVE/MERGE/INVESTIGATE.
- Волна D: один логический домен на PR, git mv, обновление Makefile, workflow, scripts и docs.
- Волна E: тесты затронутых команд, schema checks, security checks и clean-clone run.

## 5. Что добавлено текущим PR

- docs/REPOSITORY_STRUCTURE_PROFILE.md — локальная карта SAM.
- docs/REORG_PLAN.md — конкретный план безопасной миграции.
- scripts/repository-layout-audit.sh и .github/workflows/repository-layout-audit.yml — read-only advisory audit.
- .gitignore, .gitattributes и .editorconfig — отсутствовавшие базовые Git/editor правила.

Существующие исходники, Makefile, manifests и доменные каталоги не перемещаются.

## 6. Критерии приёмки

- [ ] Все Makefile targets документированы и воспроизводимы.
- [ ] Команды из cmd/ сохраняют совместимость.
- [ ] neuro/, src/, policy/, contracts/ и sql/ имеют описанные границы.
- [ ] Test discovery map основан на реальных CI targets, а не предположениях.
- [ ] Ignore rules не маскируют исходники, схемы или необходимые фикстуры.
- [ ] Schema, security и clean-clone checks проходят.
- [ ] Любое перемещение сопровождается обновлением всех consumers и отдельным PR.
