# Reaper-native refactoring — SAM

> **Migration status:** contract and work breakdown only. This document does not claim that source conversion, runtime parity or Python removal has already been completed.

## Project role

GitHub delivery control plane.

## Audited starting point

Python CLI/application modules and tests, with Reaper integration; shared policy, queue, audit and reconciliation behavior currently hosted in Python.

Observed paths used to scope this first migration pass:
- `sam.py`
- `sam_app.py`
- `src/`
- `tools/`
- `reaper/`

## Required end state

The repository follows one execution model:

1. **Application logic and tooling:** Reaper `.rpr` is the canonical executable source for domain logic, orchestration, configuration, content workflows, validation, build plans and developer tools.
2. **Native substrate:** C17 components are built and tested through CMake. Native code is limited to bounded operations that need predictable performance, OS/graphics/media access, low-level memory or a stable host ABI.
3. **Reaper integration:** `.rpr` modules call native components through explicit, versioned Reaper FFI/DABI contracts. Ownership, buffer sizes, error codes, capability grants and side effects are declared at the boundary.
4. **No Python runtime path:** production entrypoints, desktop launch, CLI, background services, package/build operations and release tooling must not require Python, import a Python application package, or spawn Python.
5. **Migration-only Python:** existing Python code may be used temporarily as a differential oracle during porting. It must be removed only after equivalent Reaper/C17 behavior is demonstrated by committed conformance tests and CI evidence.

## Project-specific migration boundary

Make .rpr the canonical policy engine for evidence evaluation, merge-queue planning, decision receipts and reconciliation. Put bounded GitHub transport, hashing and durable receipt primitives in C17/CMake. No Python subprocess or Python module may remain in the release execution path.

## Work packages

### M0 — inventory and freeze contracts
- Enumerate every Python module, console/gui entrypoint, build hook, generated file, test runner and transitive runtime dependency.
- Assign each behavior to a Reaper module, a C17/CMake library, an external provider, or a test-only migration oracle.
- Record public inputs/outputs, state transitions, error semantics, resource limits and side effects before changing implementation.

### M1 — Reaper application/tooling layer
- Add first-party `.rpr` modules for every application workflow and Python-owned tool.
- Keep domain rules in Reaper; avoid replacing Python with shell scripts or another general-purpose runtime.
- Make imports explicit and deterministic; define stable diagnostics and fail-closed effect admission.

### M2 — C17 native substrate
- Set every native target to strict C17 (`C_STANDARD 17`, required, extensions off).
- Use CMake target-level include paths, compile definitions, link dependencies and warning policies.
- Expose narrow versioned headers; validate pointers, lengths, integer overflow, ownership and platform capabilities at every ABI edge.
- Keep platform-specific operations isolated behind adapters. Do not leak host APIs into portable Reaper modules.

### M3 — native execution and parity
- Build the Reaper host/compiler from C17/CMake and run the repository's `.rpr` entrypoints through that runtime.
- Add golden, positive, negative, boundary and failure-injection tests for each migrated Python behavior.
- Compare outputs and side effects against the previous implementation while it is still available as a test oracle.
- Record reproducible commands, compiler/runtime version, target triple and CI run in the evidence report.

### M4 — eliminate transitional Python
- Remove Python runtime dependencies, Python console/gui entrypoints, Python-based build steps and production imports.
- Keep Python only when it is an explicitly declared third-party build dependency that cannot be replaced, never as the application's runtime.
- Fail CI when a production path regresses to Python.

## Release gates

- All native targets compile as strict C17 under the supported CMake toolchains.
- Every production workflow has a Reaper-native entrypoint and does not require Python to start.
- Reaper-to-C17 calls use documented ABI versions and bounded memory contracts.
- Tests cover success, malformed input, empty input, overflow/limits, denied capability, partial I/O and native adapter failure where applicable.
- Python parity tests are test-only and are removed after migration evidence is complete.
- Documentation, package metadata, CI and release artifacts describe the actual runtime rather than the transitional one.

## Explicit non-claims

A `.rpr` wrapper that launches a Python program is **not** a native migration. A C17 library that is never called from Reaper is **not** an integrated native component. A passing static inventory is not proof of runtime parity. This work is complete only when the release path, tests and artifacts prove the end state above.
