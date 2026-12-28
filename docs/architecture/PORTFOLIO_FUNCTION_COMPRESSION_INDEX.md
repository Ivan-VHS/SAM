# Portfolio function-compression architecture index

**Version:** 1.0  
**Status:** architecture baseline uploaded to active draft PR branches  
**Rule:** each repository exposes **4–40 core domain operations**; internal helpers remain private to their owning modules.

## Repository targets

| Repository | Core operation target | Architecture document | Current PR |
|---|---:|---|---|
| Pytyliki | 16 | [Core function architecture](https://github.com/Ivan-VHS/Pytyliki/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#848](https://github.com/Ivan-VHS/Pytyliki/pull/848) |
| Reaper | 18 | [Core function architecture](https://github.com/Ivan-VHS/Reaper/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#1339](https://github.com/Ivan-VHS/Reaper/pull/1339) |
| OPlague | 12 | [Core function architecture](https://github.com/Ivan-VHS/OPlague/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#688](https://github.com/Ivan-VHS/OPlague/pull/688) |
| VentuSample | 20 | [Core function architecture](https://github.com/Ivan-VHS/VentuSample/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#684](https://github.com/Ivan-VHS/VentuSample/pull/684) |
| DAK / Duck | 24 | [Core function architecture](https://github.com/Ivan-VHS/DAK/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#1126](https://github.com/Ivan-VHS/DAK/pull/1126) |
| Kaskad | 10 | [Core function architecture](https://github.com/Ivan-VHS/Kaskad/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#576](https://github.com/Ivan-VHS/Kaskad/pull/576) |
| SAM | 12 | [Core function architecture](https://github.com/Ivan-VHS/SAM/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#278](https://github.com/Ivan-VHS/SAM/pull/278) |
| Kungen | 12 | [Core function architecture](https://github.com/Ivan-VHS/Kungen/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#267](https://github.com/Ivan-VHS/Kungen/pull/267) |
| Potreby | 12 | [Core function architecture](https://github.com/Ivan-VHS/Potreby/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#85](https://github.com/Ivan-VHS/Potreby/pull/85) |
| DIND | 24 | [Core function architecture](https://github.com/Ivan-VHS/DIND/blob/codex/facade-compression-20261228/docs/architecture/CORE_FUNCTION_ARCHITECTURE.md) | [#71](https://github.com/Ivan-VHS/DIND/pull/71) |

**Portfolio total:** 160 named core operations across 10 repositories. This is a target API catalogue, not a count of every private C/Rust/C++/Go/Python/Reaper helper.

## Common architecture rules

1. **Public surface is deliberately small.** CLI, GUI, APIs and automation adapters call one of 4–40 domain operations. They do not expose every private helper as a separate product API.
2. **One dispatcher is not one god-function.** A dispatcher validates the command envelope and delegates to domain-owned operation handlers. Algorithms stay in their source modules.
3. **One owner per invariant.** Validation, authorization, state transitions and serialization must not be reimplemented by adapters.
4. **Typed request/response contracts.** Every call carries a schema version and correlation/request ID. Side effects use idempotency keys and explicit cancellation/deadlines.
5. **Stable errors.** Errors have machine-readable codes, retryability and safe diagnostics. Unknown operations fail closed.
6. **Bounded execution.** Input size, memory, concurrency, work units, retries and time are explicit. Realtime audio and kernel paths must meet their own latency constraints.
7. **Compatibility before removal.** Existing entry points become thin wrappers to the new core operation. Remove wrappers only after consumer migration and a reviewed breaking-release window.
8. **Reproducibility and evidence.** Builds, generated artifacts, benchmarks, research evidence and render outputs retain toolchain/input/version metadata as appropriate.
9. **Layering.** Transport adapter -> core operation -> domain service -> private implementation. Platform effects remain behind platform adapters.
10. **Proof by CI.** No migration is done until tests pass on the exact PR head SHA. A queued workflow is not a passing workflow.

## Required migration ledger

Each repository must maintain a symbol-level ledger with the fields: **legacy_symbol**, **source_path**, **new_operation**, **owner_module**, **adapter_path**, **tests**, **status**, **removal_release**.

Wave 0 must enumerate exported symbols, command handlers, GUI callbacks, scripts and workflow entry points. A module-to-operation mapping is an architecture map, not a substitute for that symbol-level inventory.

## Delivery status

- Architecture documents are committed to the ten active codex/facade-compression-20261228 branches.
- Existing draft PRs remain the review boundary; main has not been modified.
- The previously observed build/test workflows were queued. Treat them as unverified until GitHub reports completed, successful checks for the updated PR head SHA.
- The architecture does not claim that all operations in the target catalogue have been implemented. The facade code is a staged migration and must be expanded operation-by-operation with contract tests.
