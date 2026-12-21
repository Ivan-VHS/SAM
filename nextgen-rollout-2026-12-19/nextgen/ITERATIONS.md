# SAM — three improvement iterations

## Iteration 1 — Contract normalization and correctness
- Added immutable identity, versioned exchange contracts and a typed sample receipt.
- Tightened manifest identity, capability IDs, release train and required fields.
- Rejected malformed IDs, duplicate capabilities, undeclared contracts and timezone-naive timestamps.

## Iteration 2 — Inter-repository compatibility
- Declared provided and consumed contract IDs in ecosystem/manifest.v1.json.
- Added the 10-project provider/consumer registry and global graph audit.
- Added negative tests for foreign producers and undeclared contracts.
- Kept peer exchange data-only; no shared runtime or implicit remote write path.

## Iteration 3 — Security, reproducibility and release readiness
- Bound every sample payload to canonical SHA-256 and required provenance.
- Added tamper-detection and missing-integrity regression tests.
- Added CI with minimal contents: read permission and no install-time dependencies.
- Added project-specific guardrails to prevent overstated capability claims.

## Evidence and status
Local overlay: prepared and validated. Runtime adapter: planned, not implemented here. Native project builds/tests must run before merge.
