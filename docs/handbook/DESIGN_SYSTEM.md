# Дизайн-система — SAM

## Ivan-VHS palette
Asphalt `#101112`, Paper `#F4F1E8`, Signal Yellow `#F2D400`, Graphite `#777B80`, Line `#2A2D30`. Текст и иконка всегда дополняют цветовой статус.

## Status language
- **Eligible** — все локальные policy conditions подтверждены.
- **Pending** — ожидаются обязательные факты/проверки.
- **Blocked** — имеется конкретное запрещающее условие.
- **Request sent** — GitHub Auto-Merge request отправлен и принят/отклонён как запрос.
- **Merged** — merge подтверждён финальным состоянием GitHub.

Не смешивай Eligible и Merged. В интерфейсе показывай причины блокировки, источники данных, policy version и timestamp. Не называй Auto-Merge request успешным завершением PR.

![SAM handbook cover](assets/cover.svg)

Диаграммы должны выделять границу внешнего side effect. Логи и таблицы читаемы без цвета; identifiers, SHA и версии набираются monospace.