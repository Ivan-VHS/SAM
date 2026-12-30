# Дополнительные материалы — SAM

## Канонические источники

- [README.md](../../README.md)
- [ARCHITECTURE.md](../../ARCHITECTURE.md)
- [GETTING_STARTED.md](../../GETTING_STARTED.md)
- [CONTRIBUTING.md](../../CONTRIBUTING.md)
- [CHANGELOG.md](../../CHANGELOG.md)
- [SECURITY.md](../../SECURITY.md)
- [AGENTS.md](../../AGENTS.md)

## Комплект оператора
- Canonical Reaper policy and version.
- Full language parity matrix с состоянием тестов и версиями toolchain.
- Fixtures для missing/pending/failed/cancelled/skipped checks, approvals, drafts, labels и review threads.
- SQL schema и migration notes.
- Queue planner examples, affected graph и idempotency keys.
- GitHub permissions matrix и список необходимых scopes.
- Dry-run log format и audit retention policy.
- Deployment, credential rotation, recovery и incident runbook.

Тестовые PR/fixtures должны использовать синтетические репозитории или безопасные sandbox targets. Не включай реальное слияние в тестовый сценарий.