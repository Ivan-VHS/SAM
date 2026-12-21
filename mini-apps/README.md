# SAM Queue Kit

Мини-приложения для безопасной очереди слияний и контроля GitHub.

Контейнер объединяет **5 мини-приложений** из `Ivan-VHS/SAM`. Исходники не перемещаются и не дублируются.

## Запуск оболочки

```sh
python -m http.server 4170 --directory mini-apps
```

Откройте http://127.0.0.1:4170/. Каталог работает локально и не загружает сторонние библиотеки.

## Состав

| Мини-приложение | Источник | Статус |
|---|---|---|
| SAM Control CLI | `tools/samctl.py` | primary |
| Go Queue Orchestrator | `cmd/mq-orchestrator/main.go` | partial |
| Fleet Auto-Merge Adapter | `scripts/fleet_automerge.sh` | tool |
| Fast Queue Helper | `scripts/fast_merge_queue.sh` | tool |
| Auto-Merge Tests | `scripts/test_fleet_automerge.sh` | tool |

## Граница исполнения

Оболочка выполняет только поиск и навигацию по реестру: она открывает файлы/документы и копирует пути, но не запускает локальные команды и не подменяет существующие runtime/процессы. Все операции остаются за исходными инструментами.
