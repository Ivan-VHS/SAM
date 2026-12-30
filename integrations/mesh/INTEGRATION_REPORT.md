# SAM Unified Mesh — Integration and Verification Report

## Unified system

The bundle combines three products behind one SAM Control Center surface:

- **SAM / Gatehouse** — GitHub repository inspection, merge policy, queue planning and auto-merge requests remain SAM-owned.
- **Ynifed** — decision archive, source provenance, typed repository relationships, YNI language and contract-proof tooling remain Ynifed-owned.
- **MEMENTO** — local-first RIFT records, lifecycle, Capsule persistence and WAL recovery remain MEMENTO-owned.

The Control Center now contains a live local workbench. A decision can be captured in Ynifed and linked to a MEMENTO task. Only the decision reference and its point-in-time SHA-256 digest are copied to MEMENTO; the decision text stays in Ynifed. MEMENTO tasks, notes and alerts use the original upstream C11 RIFT library and Capsule persistence. Active records can be archived through the native lifecycle API.

## Source inventory and provenance

- Ynifed source snapshot: **572 files**.
- MEMENTO source snapshot: **458 files**.
- Total upstream files recorded in the manifest: **1,030**.
- Original MIT and Apache-2.0 license files are retained.
- Every upstream file has a per-file SHA-256 entry. Original source archive digests remain in the manifest.
- Three integration patches to Ynifed v0.2 are documented in `integrations/mesh/UPSTREAM_PATCHES.md` and their resulting source hashes are recorded in the manifest:
  1. Preserve `0.00` / `1250.50` fixed-point values as one token.
  2. Resolve v0.2 CMake fixture paths from the current source directory.
  3. Skip leading blank lines and `#` / `//` comments when detecting the `VAULT` source profile.

## Connected runtime

- Local server: `integrations/mesh/meshserve.py`.
- Bind: `127.0.0.1` only; default port `8765`.
- Same-origin API serves the frontend, Ynifed timeline, MEMENTO Capsule list, user-triggered decision capture, RIFT record creation, decision linking and explicit archive transitions.
- Request bodies are capped at 32 KiB; non-loopback Host/Origin values are rejected; there is no `shell=True`, background sync, remote fallback or telemetry.
- Ynifed SQLite and MEMENTO Capsule data live outside the repository by default in the user's OS data directory.
- Native MEMENTO adapter links the actual upstream `memento_rift` C11 library. It delegates validation, lifecycle, Capsule and WAL behavior rather than implementing a second RIFT runtime.

## Verification results

| Check | Result |
|---|---:|
| Upstream source SHA-256 manifest | 1,030 entries verified |
| Ynifed Python conformance | 133 passed; 1 optional Z3 class skipped |
| Ynifed native CTest | 6/6 passed |
| MEMENTO native RIFT / Capsule / WAL + adapter | 4/4 passed |
| SAM local runtime + HTTP integration | 10/10 passed |
| Frontend JavaScript syntax | Passed (`node --check`) |
| Unified mesh contract and frontend catalog | Passed |
| Installer dry-run / first apply / second apply | Passed |
| Installer first apply | 1,048 overlay files copied, 1 navigation link added (1,049 writes total) |
| Installer second apply | 0 files copied; all 1,048 overlay files unchanged and navigation remains singular |

The optional Z3 proof-engine test class is skipped because `z3-solver` is not installed in the test environment. The non-Z3 Ynifed Python tests all pass. The installer was exercised against a clean SAM-shaped fixture: first apply copied all 1,048 overlay files and patched one navigation link; a second apply copied zero files and detected 1,048 unchanged files.

## GitHub status

The initial shared frontend/contract/CI files are present in draft PR [#147](https://github.com/Ivan-VHS/SAM/pull/147), branch `integration/unified-product-mesh-2026-12-23`, commit `61582109a5e5f0c7e1f55931a43461c6d14ee4f07d84a104a264148a53650613`.

The improved runtime files, integration-patched upstream snapshots and expanded tests are in this updated bundle. They still need to be applied to a checkout of the PR branch before the PR is marked ready. This report does not claim that the updated 1,048-file overlay plus navigation change has already been committed to GitHub or merged into `main`.

## Install

```sh
python verify_upstream_integration.py
python apply_to_sam.py --sam-root /path/to/SAM --dry-run
python apply_to_sam.py --sam-root /path/to/SAM
python integrations/mesh/meshctl.py validate --root /path/to/SAM
python integrations/mesh/meshserve.py --root /path/to/SAM --port 8765
```