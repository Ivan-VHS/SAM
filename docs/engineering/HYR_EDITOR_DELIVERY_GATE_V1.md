# HopeYouRise editor delivery gate v1

**Task:** 2027-01-01-hyr-zig-native-profile  
**Delivery authority:** SAM  
**Product owner:** HopeYouRise  
**Policy:** exact-revision evidence only

## Required checks

A HopeYouRise editor change is eligible for review only when all required checks refer to the same commit SHA:

1. strict C17 configure/build for engine/hyr;
2. shared hyr_editor_bridge build and ABI-version smoke test;
3. CTest, including test_editor_bridge;
4. ASan/UBSan test result for native targets;
5. .NET 10 restore and Release build of editor/HyrEditor/HyrEditor.csproj;
6. publish step places the correct platform bridge library beside the editor bundle;
7. package manifest records editor version, ABI version, runtime commit and native library digest;
8. repository-local .portfolio/task.json paths exist and the Reaper 13-repository gate accepts the portfolio matrix.

Zig conformance and the Python-free archive workflow remain separate required checks when their configured build paths are enabled. A passing C17 workflow does not imply a passing Avalonia editor build.

## Evidence receipt

Each delivery receipt records repository, branch, PR number, exact head SHA, workflow run ID, workflow conclusion, job conclusions, native test summary, .NET SDK/runtime, Avalonia package version, artifact name, artifact digest and evidence timestamp.

A queued or in-progress run is pending, not successful. A missing run, stale head SHA, missing job or missing artifact is a failed gate.

## Promotion policy

- Keep the PR as draft while any required workflow is pending.
- Never enable auto-merge against a red or stale check set.
- Re-run after every source change; receipts from a previous SHA do not carry forward.
- A green CI result is build/test evidence only. It is not proof of full editor usability, GPU hardware support or complete 2D/3D engine parity.
- Record the exact failing step and preserve logs before changing code.

## Acceptance

The gate passes only when every required check and the 13-repository portfolio work order refer to the same PR head SHA and all required artifacts exist. The PR must remain unmerged until the owner explicitly promotes it.
