# Native Application 2026 — SAM implementation contract

**Product profile:** Polyglot safe auto-merge policy and merge-queue control plane.

> SAM is a backend control plane, not a desktop application. This contract adopts the relevant 2026 engineering standards without inventing a graphical product surface.

## Product boundary

Canonical Reaper policy, GitHub/Bash side-effect adapter and independently tested language adapters.

**Technology surfaces:**
- Reaper canonical policy contract
- GitHub and Bash automation adapter
- Polyglot parity implementations and tests
- SQL audit and queue persistence

**Current evidence:**
- `README.md`
- `policy/merge_queue_policy.rpr`
- `scripts/fleet_automerge.sh`
- `src/ts/merge-gate.ts`
- `sql/merge_queue_schema.sql`

**Non-goals:**
- No end-user desktop application, global hotkey or system tray is required
- No immediate merge action; the controller requests GitHub auto-merge and fails closed
- No production policy execution by the Malbolge sentinel artifact

## Architecture and interaction model

The canonical eligibility policy remains in Reaper. The GitHub/Bash adapter is the only network-side-effect surface. Other language implementations are compatibility/parity probes and must be verified independently.

| Layer | Contract |
|---|---|
| Domain | Pure eligibility policy, typed results and deterministic state transitions. |
| Platform adapter | GitHub API boundary with explicit permissions and bounded retries. |
| Persistence | SQL queue and audit records with idempotency constraints. |
| Workers | Event-driven queue processing; no unbounded busy loops or hidden retry storms. |
| Presentation | CLI and structured logs; no desktop application is required. |
| Security | Fail closed for absent, pending, failed, skipped or ambiguous checks and reviews. |

## Capability applicability

| Capability | Status | Evidence-based note |
|---|---|---|
| native ui | **NOT_APPLICABLE** | SAM is a backend control plane with CLI and automation surfaces, not a desktop product. |
| local first | **PARTIAL** | SQL queue/audit persistence exists; it is adapter-owned state, not an offline-first end-user workspace. |
| command palette | **NOT_APPLICABLE** | A desktop command palette is outside the control-plane product boundary. |
| shell integration | **NOT_APPLICABLE** | OS shell hooks are outside SAM's responsibility. |
| gpu materials | **NOT_APPLICABLE** | No end-user graphical surface is in scope. |
| accessibility | **NOT_APPLICABLE** | No end-user GUI is in scope; CLI and logs must remain structured and readable. |

## Visual identity and documentation graphics

The IVHS Triad 22 extension lives in `design-system/native-application-2026.tokens.json`. The self-contained vector mark at `assets/native-2026/sam-mark.svg` is for repository and documentation identity only. It does not imply a shipped dashboard, tray icon or GUI.

Any future status view must be information-dense, keyboard operable, high contrast and free of color-only state. Queue status, approvals, checks and retry state must remain available as structured data.

## Performance, resilience and privacy

GUI cold-start, frame-pacing and GPU-material targets are not applicable. SAM should measure queue decision latency, API latency, throughput, retry rate, duplicate suppression, and queue recovery instead. Use bounded retries with jitter, idempotency keys and fail-closed decisions.

Store credentials only in GitHub Actions secrets or OS credential stores. Never print tokens. Redact personal paths and private identifiers from diagnostic logs. Use TLS 1.3 with strict certificate validation and pin third-party Actions to reviewed revisions.

## Verification and release acceptance

- Validate the profile, semantic tokens and self-contained SVG in `.github/workflows/native-application-2026.yml`.
- Keep cross-language parity fixtures for every supported decision state.
- Test missing, pending, skipped, cancelled and failed checks; each ambiguous state fails closed.
- Test rate limiting, API timeouts, permission denial, duplicate events and stale queue snapshots.
- Verify that the worker requests GitHub auto-merge and never performs an immediate merge.

**Current state:** CI validates documentation/design contract artifacts only. It does not certify new queue behavior, production observability or API performance.
