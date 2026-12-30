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

## Engineering audit and corrective work — 2026-12-28

The initial PR implementation was audited against real source signatures, build definitions and failed GitHub Actions logs. The following defects were confirmed and corrected in the same PR branches:

| Repository | Confirmed issue | Correction committed |
|---|---|---|
| Pytyliki | CMake configured an object-library include path before the object target existed; the Windows screenshot job targeted a legacy GUI disabled by project policy; one architecture probe bypassed the portable atomic layer and failed under MSVC. | Moved include configuration after target creation; screenshot workflow now launches the supported Python desktop over the native workbench CLI; added a portable signal-fence abstraction and moved the probe to it. |
| Reaper | The browser workflow passed unsupported `cache: false` to setup-node; Web conformance exposed an unimported `Neuro456`; the BAV peer parity step blocked ordinary PRs because of unrelated peer drift; architecture Markdown whitespace failed the quality gate. | Removed the invalid setup-node input; imported the runtime service; moved strict peer parity to schedule/manual/main-push; removed trailing whitespace. |
| OPlague | Desktop Rust code called a nonexistent Slint setter (`set_status_message`) while the generated property is `status-text`. | Replaced the call sites with the generated `set_status_text` method. |
| VentuSample | The facade treated partial input capture as successful. | Capture now succeeds only when the full block is accepted and no overflow is reported; regression coverage includes the armed-track recording lifecycle. |
| DAK | Combat tick facade accepted an unbounded tick count and leaked invalid-start exceptions. | Added a bounded tick ceiling and translates invalid start configuration to the response error. |
| Kaskad | New tests used pytest-style functions while required CI discovers unittest tests. | Converted facade tests to `unittest.TestCase`. |
| SAM | The JSON command input had no byte ceiling and did not preserve a request ID; batch bisection had no maximum batch size. | Added a 1 MiB request ceiling, request-ID validation/echo, a 4096-item bisection ceiling and regression tests. |
| Kungen | Practice commands could choose inconsistent default-store paths; captured stdout/stderr was not serialized; the facade tests were not discovered by the existing CI workflow. | Routed all practice defaults through the canonical private store, serialized facade-managed output capture, converted tests to unittest and added them to the documentation CI workflow. |
| Potreby | Combat facade could perform unbounded tick work and allowed invalid setup exceptions to escape; browser workflow did not initialize the SHA-256 Git object format and had an invalid Node cache option. | Bounded simulation ticks, normalized invalid-start errors, and corrected browser checkout/Node setup. |
| DIND | The new Reaper-language facade test existed but was not run by the Python test discovery path. | Added syntax-check and execution steps to the pinned Reaper CI job; strengthened assertions for the ImageForge schema and successful project validation. |

## What is verified and what is not

- All ten architecture documents and the portfolio index are present on their active PR branches.
- Every repository target is within the 4–40 core-operation range. The catalogue contains 160 **target** domain workflows in total.
- The facade pilots and their regression tests are present in the ten PRs; language/build integration has been added where the project uses CMake, Cargo, Go, unittest or Reaper CI.
- The GitHub Actions status was checked again on the latest PR head SHAs: there were no completed failing checks at that snapshot, but the required native build and test workflows were still queued or pending. Do not treat them as passing.
- The PRs remain drafts. No change was merged to `main`.

## Remaining work before calling consolidation complete

1. Finish Wave 0 for each repository: enumerate **every** exported symbol, CLI command, GUI event handler, script entry point and workflow command. The source-module groupings in the architecture documents are not yet a complete symbol-level census.
2. Populate each repository's traceability ledger with `legacy_symbol -> core_operation -> owner_module -> callers -> tests`. No old entry point should be removed until all callers are routed or retained as compatibility wrappers.
3. Expand each facade pilot from the current vertical slice to its full target catalogue. Some projects currently expose only four or five facade variants even though their target catalogue is larger.
4. Wait for the relevant C/C++/Rust/Go/Python/Reaper build and regression workflows to complete on the exact latest PR SHA. Fix any newly surfaced failure before marking a PR ready.
5. Review the resulting public API count and compatibility surface, then mark PRs ready for review only after the migration ledger and CI evidence are complete.

**Audit verdict:** the work improves architecture and has removed several concrete CI/build/runtime defects, but the ten-repository compression is still a staged migration. It is not yet accurate to claim that every existing small function has been migrated or that every project has passed its full native regression matrix.
