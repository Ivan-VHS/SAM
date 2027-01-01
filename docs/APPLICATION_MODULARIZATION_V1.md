# SAM — Application Modularization v1

**Product boundary:** SAM GitHub Delivery Control Center; SAM CLI  
**Portfolio task:** `2027-01-01-application-modularization`  
**Status:** canonical target map created; source migration is not yet claimed complete.

## User-facing product

Keep the complete SAM experience intact. The user reaches the product through: reaper/application_core.rpr; cmd/mq-orchestrator/console_shell.rpr. The internal modules below are ownership boundaries, not separately installed apps or disconnected user workflows.

## Canonical module ownership

| Module | Responsibility | Owns | Contract |
|---|---|---|---|
| `repository-evidence` | Collect repository and pull request state, reviews, checks, branch rules and source revision evidence. | repository snapshot, PR evidence bundle | GitHub evidence contract |
| `merge-policy` | Evaluate merge eligibility fail-closed against required reviews, status checks, protections and policy version. | policy rules, eligibility decisions | merge gate contract |
| `queue-planner` | Build deterministic, reviewable merge order and dependency-aware queue plans without performing remote writes. | queue plan, dependency constraints | queue plan schema |
| `github-actuator` | Perform only explicitly approved GitHub actions and never bypass repository protections or approval gates. | remote action request, action receipt | GitHub actuator interface |
| `reconciliation-audit` | Re-read remote state after actions, distinguish accepted requests from completed merges and keep durable audit history. | reconciliation receipt, audit trail | delivery receipt schema |
| `control-center-cli` | Present one complete operator experience over shared policy, queue and reconciliation services. | operator navigation, CLI commands, workspace state | application command API |

Implementation roots currently identified: `reaper/`, `cmd/`, `config/`, `docs/`, `tests/`. Machine-readable ownership is recorded in `config/application-modules.v1.json`.

## Canonical data and compatibility

- Public APIs, ABI, schemas and stable identifiers remain canonical under their current owners.
- Versioned merge gate, evidence, queue, audit and GitHub actuator contracts remain canonical in SAM's policy and contract registry.
- Repository inventory, PR evidence, queue plans, policy decisions and delivery receipts remain SAM domain records; remote GitHub remains authoritative for actual PR state.
- Control Center and CLI share one settings/policy source; credentials remain in approved host secret stores and never copied into project data.
- Decision receipts, reconciliation outcomes, audit records and queue history are append-only or explicitly versioned, never silently replaced.
- Policy version, source PR SHA, branch protection snapshot, required checks and remote action receipt remain bound to every decision.
- Old entry points are not renamed or deleted during this initial inventory. Exact aliases are registered only after caller and entry-path discovery; none are guessed.
- Once identified, a legacy name becomes a temporary thin facade to the canonical module. It must not keep independent state or duplicate behavior.

## Migration order

1. Inventory actual files, callers, settings stores, serialized formats, generated outputs and entry points.
2. Consolidate one responsibility at a time behind its canonical public contract.
3. Route known old names through compatibility facades and migrate internal callers.
4. Verify normal, boundary, failure, persistence, restart and recovery parity.
5. Retire superseded implementations and aliases only after every cleanup gate is evidenced.

## Cleanup gate

Do not delete implementation code, user data, content, settings, project files or history in this phase. Physical cleanup requires no live callers, migrated external consumers, passing parity tests, validated persistence, tested rollback and updated builds/CI/docs/packages. Every retirement must record deleted paths, successor module and verification evidence.

The portfolio-wide rules are maintained in [Reaper's modularization standard](https://github.com/Ivan-VHS/Reaper/blob/main/docs/APPLICATION_MODULARIZATION_PORTFOLIO_STANDARD_V1.md). The schema is [application-modules.v1.schema.json](https://github.com/Ivan-VHS/Reaper/blob/main/schemas/application-modules.v1.schema.json).

## Existing local task-path compatibility

This repository's current local portfolio workflow still consumes `config/.portfolio/task.json`. It is retained as a temporary compatibility mirror of the canonical root `.portfolio/task.json`; its pre-migration content is archived under `config/.portfolio/history/`. Remove this path only after the workflow and all callers migrate and CI verifies the root path exclusively.
