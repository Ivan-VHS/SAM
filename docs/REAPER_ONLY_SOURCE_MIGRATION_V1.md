# Reaper-only source migration — SAM

**Repository:** `Ivan-VHS/SAM`  
**Status:** inventory captured; code migration has not been completed.  
**Canonical target:** Reaper (`.rpr`).  
**Shared standard:** [Reaper-only source migration v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/REAPER_ONLY_SOURCE_MIGRATION_V1.md).

## Current source baseline

The pinned inventory is [`.migration/reaper-only-source-inventory.v1.json`](../.migration/reaper-only-source-inventory.v1.json). It records each detected tracked source/DSL file with its path and blob SHA from the `main` snapshot.

| Measure | Count |
|---|---:|
| Tracked source/DSL files | 67 |
| Existing Reaper-profile sources | 18 |
| Legacy-language sources | 49 |

The inventory does not infer generated/third-party ownership and does not yet parse scripts embedded in declarative files.

## Migration scope

Translate merge-queue state machines, scheduling/orchestration, worker and risk logic, policy evaluation, neural-contract behavior, adapters, CLI, test harnesses and automation into Reaper. Preserve queue ordering, concurrency invariants, database records and external SCM contracts.

All repository-owned application and system logic, test logic, CLI/GUI logic, libraries, handlers, generators, validators and automation must become Reaper source. The modules remain in this repository under current ownership.

## Required execution order

1. Assign every inventory entry an owner, behavior contract and target `.rpr` module.
2. Port tests and record golden, malformed-input, boundary and deterministic reference vectors.
3. Implement Reaper replacements while preserving storage/record formats, protocol behavior, error semantics, ordering and resource limits.
4. Run old and new implementations against identical fixtures; do not weaken valid invariants to force a pass.
5. Switch consumers, build graphs, workflows, packaging and release scripts to Reaper.
6. Remove old runtimes and source only after the clean-host build, dependency audit and approval gates pass.

## Repository policy

- New repository-owned product/system logic is authored in Reaper.
- Existing implementations remain as compatibility references until parity is proven.
- Declarative schemas, manifests, content and third-party licenses remain intact.
- No direct writes to `main`; use reviewed PRs.
- Legacy retirement is currently **blocked**.
