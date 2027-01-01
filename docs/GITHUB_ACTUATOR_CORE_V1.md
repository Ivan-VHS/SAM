# SAM GitHub Actuator — Core v1

**Product owner:** SAM  
**Integration:** SAM's unified application package and Control Center  
**Runtime:** Python standard library, TOML configuration  
**Default posture:** local read-only; fail closed

## Product role

GitHub Actuator is an internal module of the one SAM application. It is not a competing CI product and does not introduce a second GitHub merge-write path. Existing SAM fleet auto-merge remains the sole approved remote write adapter; GitHub branch protection remains authoritative.

## Runtime entry points

~~~sh
python -m sam                         # one SAM Control Center
python -m sam actuator status         # Actuator read model
python -m sam actuator verify         # architecture conformance probe
python -m sam actuator events         # verify and list event ledger
python tools/sam-actuator.py --help
~~~

The Control Center reads GET /api/v1/actuator/overview from the loopback-only SAM server. The endpoint is read-only and reports the actual local runtime state; it does not claim a live GitHub session.

## Implemented core

- **Execution context:** frozen context fields, full commit-ref validation, conservative clearance assignment and SHA-256 context digest. Webhook payloads are untrusted unless the caller supplies independently verified signature evidence.
- **Artifact chain:** SHA-256 file digest, chain/context binding and HMAC-SHA256 sidecar signature. The key comes from SAM_ACTUATOR_SIGNING_KEY (minimum 32 UTF-8 bytes); it is never written to the repository. Verification authenticates the seal before reading artifact bytes.
- **Architecture probe:** TOML-defined dependency restrictions and actionable violation records. The repository walk and emitted violations are sorted deterministically; a missing/non-directory repository root returns `REPO_ROOT_INVALID` rather than an empty successful report.
- **Merge adjudicator:** pure, deterministic decision; missing, unknown or failed required evidence denies readiness.
- **Impact graph:** changed-file target selection with mandatory sanity and artifact-seal stages; unmapped changes fall back to the full suite.
- **Event ledger:** append-only JSON Lines log with a SHA-256 hash chain and tamper detection.
- **Operator surface:** one CLI route plus live local Control Center panel backed by the same service read model.
- **CI integration:** focused workflow executes the standard-library test suite and architecture probe.

## Security and compatibility notes

The first seal implementation deliberately uses HMAC-SHA256 from the Python standard library. It is not described as Ed25519 or as a public-key signature. A production cross-runner signer/verifier adapter can move to Ed25519 after its key custody, rotation and trust-root contract is selected. No weak generated fallback key is used.

The current architecture probe is a lightweight dependency/include scanner, not a full compiler AST for every supported language. Its file traversal and violation ordering are deterministic, while a missing repository root is rejected explicitly. Its findings are blockers where configured, but absence of findings is not a proof of whole-program correctness.

All remote writes remain disabled in this module. It does not request auto-merge, merge PRs, alter branch protection, delete branches, rotate GitHub secrets, provision runners, or send external alerts. Those capabilities require authenticated host adapters and separate permission review.

## Configuration

- .actuator/config.toml — runtime, digest and impact-target defaults.
- .actuator/architecture.toml — dependency boundary rules.
- .actuator/state/events.jsonl — local append-only audit state, created only when an event is emitted; do not commit runtime state.

## Explicitly not yet implemented

Live GitHub evidence normalization (checks, reviews, unresolved threads, branch rules and freshness), Ed25519 signatures, reproducible dual-host builds, SBOM/provenance verification, runner sandbox provisioning, OIDC credential rotation, infrastructure reconciliation, telemetry storage, external alert delivery, disaster-recovery orchestration and domain-specific media/compiler probes are next adapters. The UI marks these as next adapters rather than reporting them as complete.

## Verification

~~~sh
python -m unittest discover -s tests -p 'test_actuator_*.py' -v
python -m sam actuator verify --repo .
python -m sam actuator status --repo . --format json
~~~
