# Auto-Merge & Merge Queue Architecture (v10.0.0 — Hardened Trunk & Multi-Repo Fleet Auto-Merge)

Версия **10.0.0** усиливает правило ветвления `main-green-trunk` и добавляет многорепозиторный коннектор автомерджа (`scripts/fleet_automerge.sh`, `.github/federation-repos.json`, `.github/workflows/fleet-automerge.yml`), подключающийся к списку репозиториев и автоматически включающий автомердж для подходящих PR.

## Усиление `main-green-trunk`
- Удалён безусловный обход (`bypass_mode: "always"` с `actor_id: 0`), заменён на явный `exempt` для интеграции очереди слияния (`actor_id: 104`).
- Добавлены правила `deletion`, `non_fast_forward` и `required_signatures`, чтобы историю `main` нельзя было удалить, перезаписать force-push или пополнить неподписанными коммитами.
- Сохранены строгие проверки PR (`required_approving_review_count: 1`, `dismiss_stale_reviews_on_push: true`, `require_code_owner_review: true`, `require_last_push_approval: true`, `required_review_thread_resolution: true`, `allowed_merge_methods: ["squash"]`), обязательные статусы (`fast-static-gates`, `affected-dispatcher`, `contract-compatibility`, `merge-queue-verdict`) и `merge_queue` (`ALLGREEN`, батч до 5).

## Подключение к остальным репозиториям
1. Укажите целевые репозитории в `.github/federation-repos.json`.
2. Задайте секрет `FLEET_GH_TOKEN` (с правами на чтение PR/статусов и запись меток/автомерджа в целевых репозиториях) либо запустите `bash scripts/fleet_automerge.sh` локально через `gh auth login`.
3. Workflow `.github/workflows/fleet-automerge.yml` запускается каждые 10 минут или вручную (`workflow_dispatch`, включая безопасный `dry_run`).
