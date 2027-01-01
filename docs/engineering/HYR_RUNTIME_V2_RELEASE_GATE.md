# HYR runtime v2 release gate

**Task:** `2027-01-01-hyr-reaper-runtime-expansion-v2`  
**Owner:** SAM — guarded delivery and evidence receipts.

## Required checks on the same source SHA

1. Reaper source check for `tests/hope_you_rise_runtime_v2.rpr`.
2. Reaper reference-engine conformance marker: `HOPE_YOU_RISE_REAPER_RUNTIME_V2:PASS`.
3. Reaper VM conformance marker: same marker, same source commit.
4. HYR C17 compile and CTest.
5. Zig 0.17.1 formatting, full runtime build (`zig build`), complete native/editor/Linux tests (`zig build test`), and independent numeric/geometry conformance.
6. Optional provider jobs (SDL2, PNG/JPEG/WebP) when explicitly enabled.
7. Portfolio gate: all 13 local task records and their deliverable paths exist.
8. Public consumer gate: build and run `hyr-minimal-game` through CTest and Zig; it must use only the public C17 headers.
9. All checks above must refer to the same HopeYouRise source SHA; a changed head invalidates the receipt.

## Receipt

Record repository, branch, source SHA, workflow ID/URL, toolchain versions, check IDs, exit conclusions, uploaded artifact name and SHA-256. Do not combine results from different commit SHAs into a synthetic green result.

## Promotion policy

A failed or pending check blocks verified promotion. Re-run only failed jobs when the source SHA remains unchanged; any source change invalidates prior verification receipts. Branch protection and review policies remain authoritative.

## Current status

The workflow and checks are committed. The task remains `implemented`, not `verified`, until GitHub Actions reports successful runs for the exact current head.
