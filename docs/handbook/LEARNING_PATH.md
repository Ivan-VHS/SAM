# Учебный маршрут SAM

## 1. Понять каноническую политику
Открой Reaper policy definition и прочитай eligibility conditions. Зафиксируй, какие условия считаются обязательными, какие статусы блокируют и как обрабатываются отсутствующие данные.

## 2. Проверить модель Pull Request
Разбери open/closed, draft, title convention, required CI, approval count, unresolved review threads, blocking labels и явный opt-in на Auto-Merge.

## 3. Проследить adapter boundary
Найди GitHub/Bash adapter. Проверь, что он собирает факты, вычисляет eligibility и только отправляет запрос Auto-Merge. Не используй немедленный merge endpoint как замену GitHub policy engine.

## 4. Сопоставить языковые реализации
Выбери одну eligibility fixture и прогони через две разные реализации. Убедись, что они дают одинаковый результат и одинаковую причину блокировки.

## 5. Изучить очередь
Разбери speculative queue planning, affected graph и idempotency. Уточни, где решение чистое/детерминированное, а где есть сетевой side effect.

## 6. Безопасно менять политику
Сначала добавь fixture, затем canonical policy update, далее обнови mirrored adapters и parity tests. Запусти dry-run до реального запроса на GitHub. Не включай реальные merge действия в локальные тесты.

## Признак освоения
Ты можешь доказать, почему PR разрешён или заблокирован, объяснить fail-closed путь и показать, что adapter никогда не объединяет PR в обход GitHub.