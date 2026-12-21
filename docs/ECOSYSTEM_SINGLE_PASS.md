# Ecosystem Single Pass

SAM is the versioned control plane for the shared C# contracts and the cross-repository build.

## Shared project

- Directory.Build.props centralizes the supported framework and compiler defaults.
- Ecosystem.Contracts contains GamePhase, FrameInput, LoopModifiers, RunReport, native interop layouts, URI parsing, report validation and frame-budget evaluation.
- Ecosystem.Telemetry.EcosystemSink writes validated JSON reports through a same-directory temporary file and overwrite move.
- Ecosystem.Contracts.SmokeTests verifies the managed contracts, URI grammar, JSON output, atomic replacement and Span-based C ABI round trips.
- The native headers are compiled with both C11 and C17.

## Reusable workflow

Repositories call .github/workflows/reusable-ecosystem-single-pass.yml at an immutable SAM commit. Each caller provides a small .ecosystem/adapter.json that declares its owner, repository and adapter role. The reusable workflow builds the shared package, runs its smoke tests, publishes a single-file utility for win-x64 and linux-x64, and builds the caller's own C# and native projects when they exist.

The absence of a local .NET project is not treated as a build failure: the shared contract is still built and tested. Existing repository-specific workflows remain responsible for product tests and feature validation.

## Runtime boundary

A shared contract and passing build do not mean every product adapter is already implemented. Hardware-profile normalization, the Reaper differential runner, Kaskad benchmark aggregation, Ynifed queue integration and Kungen asset checks still need their product-owned code to consume these contracts. Duck OS owns the run-report schema and checks its existing game-input ABI against the shared native layout.

Arcade1B DX was not present in the connected source repositories during this integration pass. The URI parser and telemetry contract are ready, but the actual Arcade1B executable, slot catalog and operating-system URI registration cannot be claimed until that source is available.
