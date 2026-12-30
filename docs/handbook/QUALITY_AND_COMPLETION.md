# Качество и доказуемая готовность — SAM

## Обязательный test matrix
| Сценарий | Ожидаемое решение |
|---|---|
| PR closed | Block |
| Draft PR | Block |
| Wrong title convention | Block |
| Missing required CI check | Block / unknown, fail closed |
| Pending, failed, cancelled or skipped required check | Block |
| Insufficient approvals | Block |
| Unresolved review thread | Block |
| Missing explicit Auto-Merge opt-in | Block |
| Blocking label present | Block |
| GitHub rules reject request | No claim of merge; record rejection |
| All evidence valid and conditions met | Request GitHub Auto-Merge; do not claim immediate merge |

## Evidence
Each decision should contain PR identity, head SHA, policy version/hash, normalized check states, approvals, thread status, labels, exact reason codes, timestamp and adapter version. Dry-run evidence and live GitHub result are different records.

## Шкала 0–100
Пять областей по 20 баллов: canonical policy and architecture; adapter implementations; cross-language parity and negative tests; operator docs/UX; versioning, audit and release. 20 баллов возможны только при независимом тестировании каждого языка и fail-closed cases.

## Gate для 100%
100% означает, что заявленные policy rules покрыты positive/negative fixtures, adapters согласованы, side effects ограничены Auto-Merge request, audit trail проверяем, а final merge остаётся под контролем GitHub. Нельзя считать запрос Auto-Merge доказательством фактического merge.