# HYR runtime qualification gate v1 — SAM

**Owner:** SAM delivery policy and remote-state reconciliation  
**Target:** HopeYouRise runtime adoption branches  
**Status:** policy specification; does not bypass branch protection or claim CI has already passed.

## Required evidence

A HYR runtime PR is eligible for guarded auto-merge only when all applicable evidence is current for the exact head SHA:

1. strict C17 build with warnings treated as errors for new runtime modules;
2. focused unit/conformance tests for the changed subsystem;
3. full CMake/CTest suite;
4. Zig build/test path when the changed source is part of the Zig project;
5. ASan/UBSan on supported toolchains;
6. ABI compatibility and stale-generation tests for public interfaces;
7. optional backend build/tests when the PR changes Jolt or a graphics provider;
8. cross-repository contract compatibility for DAK, Reaper, Potreby or Pytyliki changes.

## Fail-closed behavior

Missing, stale, skipped or inconclusive checks do not count as passing. A green workflow from an earlier commit cannot qualify the current head. A test declaration is not evidence that the test ran.

SAM must distinguish:
- requested workflow;
- completed workflow;
- failed/cancelled workflow;
- required check absent;
- auto-merge requested;
- pull request actually merged.

Do not enable auto-merge until repository policy, review rules and current-head checks all pass. Preserve the decision receipt and the exact commit/check identifiers.
