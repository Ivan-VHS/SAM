# HYR Zig CI delivery gate

**Task:** `2027-01-01-hyr-zig-native-profile`  
**Owner role:** SAM — guarded GitHub delivery, CI policy and audit receipts.

## Required receipt fields

A successful Zig verification receipt must record the repository and branch, exact commit SHA, Zig version, target triple, workflow run URL, formatter result, unit-test result and artifact digest. The receipt distinguishes these states:

- `configured`: workflow and toolchain pin exist;
- `executed`: workflow ran against the cited commit;
- `passed`: every required command succeeded;
- `failed`: at least one command failed and the failing step is retained.

A setup step or a green C17 job does not imply that Zig passed. Do not mark a release verified while the Zig workflow is pending.

## Delivery guard

Only promote an artifact after C17 CTest and Zig conformance have both passed on the same source commit. Branch protection remains authoritative; no workflow may force-push, bypass a required review or change merge policy.

## Python-free bundle

The HopeYouRise artifact inventory must reject Python source/runtime files and Python-only metadata. This restriction does not rewrite SAM's own orchestration implementation.
