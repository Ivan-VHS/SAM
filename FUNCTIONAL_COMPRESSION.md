# Functional Compression Contract — SAM

**Target:** SAM merge automation and queue control plane  
**Status:** Target architecture added; source-code migration remains gated on caller/dependency audit and parity tests.

Свести merge orchestration к четырём вызовам с единой fail-closed policy; планирование остаётся без побочных эффектов, единственный GitHub actuator находится в commit.

## Four public orchestration mechanisms

| Mechanism | Responsibility | Existing operation families absorbed |
|---|---|---|
| `resolve` | Снять неизменяемый PR snapshot по точному head SHA: repository, branch rules, checks, reviews, labels, threads и timestamps. | PR intake, SHA validation, check/review normalization, repository policy snapshot, evidence freshness |
| `plan` | Построить dependency/impact graph и допустимый порядок queue; не выполнять GitHub mutations. | affected-component graph, queue ordering, dependency scheduling, blocker aggregation |
| `execute` | Детерминированно вычислить merge eligibility и reason codes по canonical policy; fail closed на missing/stale/ambiguous evidence. | merge gate evaluation, queue admission, compatibility/conformance decisions |
| `commit` | Записать decision receipt и при явном разрешённом intent запросить GitHub auto-merge через единственный allow-listed actuator. | receipt emission, audit log, allow-listed auto-merge request, observed-result capture |

## Implementation owners

- `contracts/merge_gate.v1.json`
- `tools/samctl.py`
- `cmd/mq-orchestrator/`
- `src/ts/`
- `src/rust/`
- `policy/`
- `src/ts/merge-gate.ts`
- `policy/merge_queue_policy.rpr`
- `cmd/mq-orchestrator/internal/mergegate/`
- `scripts/fleet_automerge.sh`
- `contracts/`

## Non-negotiable guards

- No direct/instant merge and no branch-protection bypass; actuator may request auto-merge only.
- Planning and gate evaluation are side-effect-free; commit is idempotent and auditable.
- Every snapshot and receipt is bound to exact PR head SHA and policy version.
- Missing, stale, pending or ambiguous evidence blocks queue admission.

## Migration order

1. Inventory exported functions and real call sites; separate wrappers, data/config and leaf algorithms.
2. Move repeated formats, presets, thresholds, units and profiles into typed registries.
3. Route public operations through the four mechanisms while retaining specialized handlers.
4. Add parity tests for normal, boundary, failure, determinism and compatibility cases.
5. Delete a duplicate public implementation only after proving it has no remaining callers and CI passes.

**Important:** This contract does not claim the source-code migration is already complete. Existing implementation files remain untouched in this first commit.
