# SAM — System Core

**Canonical graph:** `.architecture/system-core.v1.json`  
**Schema:** `.architecture/system-core.v1.schema.json`  
**Validation:** `python tools/validate_system_core.py`

This repository is organized as a domain-owned modular monolith. The composition root coordinates the subsystems below; it does not reimplement their algorithms or absorb responsibilities owned by another project.

## Composition root

`composition` is the sole declared composition entrypoint. The former universal two-by-100 engineering/release checklist has been retired; SAM's obligations are defined only by its own merge-admission, actuator and delivery-evidence modules. Every subsystem must be reachable through its dependency graph; cyclic dependencies are rejected.

## Owned subsystems

### `change-intake`

Change classification, impact and required evidence determination.

Sources: `reaper/application_core.rpr`, `reaper-ops/change_impact.rpr`

Verification: `policy/tests/reaper_mergegate_tests.rpr`
### `merge-admission`

Fail-closed merge gating and approval requirements.

Sources: `reaper/application_core.rpr`, `policy/reaper_mergegate.rpr`

Verification: `tests/test_actuator_core.py`, `policy/tests/reaper_mergegate_tests.rpr`
### `actuator`

Authorized, idempotent GitHub actions through the production worker.

Sources: `docs/GITHUB_ACTUATOR_CORE_V1.md`, `modules/polyglot-native/tests/polyglot_smoke.c`

Verification: `tests/test_actuator_core.py`
### `delivery-evidence`

Commit receipts, CI outcomes and immutable delivery evidence.

Sources: `dashboard/delivery_metrics_tests.rpr`, `distribution/standalone/manifest.v1.json`

Verification: `distribution/tests/test_build_suite.py`

## Lifecycle and evidence

Initial state: `cold`. Readiness is granted only after required dependencies complete their own initialization and verification. The validator checks module identity, dependency closure, cycle freedom, lifecycle references and the existence of every declared source and test file.

## Architecture authority

The system-core graph is the active source of subsystem ownership, dependency order, lifecycle and evidence references. Older numbered catalogues and rule registers are historical input, not independent backlogs or completion scores. A future capability belongs in the owning subsystem with a versioned contract and executable verification; it is not added as another top-level checklist item.

## Boundaries

- The composition root orchestrates owned modules; it does not duplicate their domain algorithms.
- Cross-repository capabilities are consumed through versioned contracts and explicit adapters, never shared mutable state.
- A declared capability is not evidence of execution, hardware access, safety, or production readiness.
