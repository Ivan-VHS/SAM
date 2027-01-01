# Rift Warden — guarded release gate v1

**Status:** proposed evidence policy for the DAK Rift Warden desktop package. Auto-merge stays disabled until every blocking check has a current passing result.

## Required evidence

| Gate | Required evidence | Blocking condition |
|---|---|---|
| C11 simulation | `dak-arcade1b-fused-core` test pass | nondeterminism, invalid state, wrong phase or seal count |
| Warden combat | attack cadence and six-seal regression tests | any strike outside 36-tick schedule or win before/after six valid seals |
| CMake integration | configure and build `dak-desktop`, `rift_warden`, `aether_relay` | missing target, wrong output path, Qt link failure |
| Native host smoke | `rift_warden --self-test` under offscreen Qt | non-zero exit, crash or missing app entry |
| Catalogue | native game-catalogue contract test | missing Rift Warden entry or `launchable: true` while qualification is pending |
| Illidia launch | packaged Gaming Center launches the bundled executable by explicit path | shell-based launch, path escape, missing binary or permission escalation |
| Visual regression | reviewed screenshots at 16:9 and narrow/9:16 crop | unreadable telegraph, phase, health, six seals or clipped controls |
| Package integrity | artifact inventory + SHA-256 manifest | missing Qt runtime dependency or untracked executable |
| Platform qualification | Windows and Linux result records; macOS only when built by its supported job | any claimed platform without a successful run |

## Fail-closed rules

1. A successful commit or an opened PR is not test evidence.
2. A built executable is not a runtime-qualified release.
3. The game catalog must remain `launchable: false` until smoke, package, launcher and visual gates have passed for the target platform.
4. Require current required checks and human review before queue eligibility.
5. Never enable auto-merge, bypass branch protection or merge a release solely because this document exists.
6. Reconcile GitHub's remote state after each permitted action; distinguish requested merge from completed merge.

## Current release posture

The DAK branch includes the C11 tests, Qt host integration, launcher and catalogue updates. No local build or target-platform package test has been run in this work session. Therefore the current posture is **qualification pending**, not release-ready.
