# Experience 2027 — Portfolio Adoption Map

**Purpose:** turn the 90-point experience backlog into an executable, repository-owned roadmap. This document assigns each capability to the product that can own its behavior, data and tests. It is an adoption map, not a statement that every capability is implemented.

## Active implementation increments

| Work item | Repository | Delivered increment | Current status |
|---|---|---|---|
| MORA experience v1 | [DAK PR #700](https://github.com/Ivan-VHS/DAK/pull/700) | Host-shell layouts (Bento/feed/kanban/table), density, scheduled themes, accessibility preferences, focus mode, workspace profiles, command palette actions, pinned shortcuts, preference import/export and regression tests | Draft PR; CI was queued when this map was prepared |
| RIFT workspace portability v1 | [MEMENTO PR #143](https://github.com/Ivan-VHS/MEMENTO/pull/143) | User-selected workspace export/import, preflight validation, explicit replacement, timestamped recovery copy, RIFT round-trip test | Draft PR; CI was queued when this map was prepared |
| Local automation rules v1 | [Ynifed PR #163](https://github.com/Ivan-VHS/Ynifed/pull/163) | Versioned local event rules, condition matching, dry-run CLI, idempotent notification outbox and explicit no-shell/no-network action boundary | Draft PR; CI was queued when this map was prepared |
| Cancellable render sessions v1 | [VentuSample PR #490](https://github.com/Ivan-VHS/VentuSample/pull/490) | Real WAV export progress, cooperative cancel in offline render, partial-pack cleanup that preserves unrelated files, cancellation regression tests | Draft PR; CI was queued when this map was prepared. PR #489 was superseded after rebasing onto current main. |

These increments implement only a subset of the backlog. The implementation source and each PR's CI status are the authority for delivery.

## Ownership rules

- **DAK / MORA** owns the shared host-shell experience: navigation, adaptive layout, accessibility controls, preferences, local permissions UI and entry points.
- **MEMENTO** owns local-first records, history, recovery, portable workspace data and conflict presentation.
- **VentuSample** owns audio-session UX, render feedback, sound/haptic choices where the host supports them, and audio export presets. It remains an offline workstation unless a separately reviewed service is added.
- **Reaper** owns language/IDE affordances, editor command maps, prompt/rule versioning for Reaper-authored workflows and checked execution contracts.
- **Ynifed** owns decision/catalogue intelligence, explicit workflow rules, semantic relationship analysis, deduplication proposals and community templates.
- **DuckID inside DAK** owns provider identity mediation, credential boundaries and session revocation. It is not a blanket permission grant to every app.
- **SAM** owns portfolio policy, CI/release integrations, automation admission, cost/limit policy and telemetry governance.
- **Pytyliki, OPlague, Kaskad and Kungen** own domain-specific screens and workflows while consuming shared DAK presentation/accessibility contracts where technically appropriate.

## Capability-to-repository map (all 90 items)

### 1–15 · Visual system and composition

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 1 | DAK / MORA | Persist a validated Bento/feed/kanban/table layout choice; each layout retains keyboard navigation and narrow-screen behavior. |
| 2 | DAK + VentuSample | Shared elevation, glass and border tokens; allow a reduced-effects profile for low-power devices. |
| 3 | DAK | DPI-aware type scale and user text zoom; validate 100–200% scaling without clipping. |
| 4 | DAK + VentuSample | Derive accent candidates from trusted local media metadata, then enforce contrast thresholds before applying. |
| 5 | VentuSample + DAK | Optional lightweight animated cover previews; pause when off-screen, hidden, reduced-motion or battery-saver mode is active. |
| 6 | DAK / MORA | Quiet-canvas profile hides secondary chrome while keeping escape/navigation and essential status visible. |
| 7 | DAK / MORA | Test 16:9 4K, ultrawide, split/foldable and narrow viewport breakpoints; cap content width instead of stretching text. |
| 8 | DAK | Shared icon geometry and stroke/fill/duotone variants with semantic labels. |
| 9 | DAK | Glanceable and detailed card density; selection remains keyboard and screen-reader discoverable. |
| 10 | DAK + each app | Empty states include a safe first action, sample/template path and explicit data boundaries. |
| 11 | DAK + MEMENTO | Status, freshness and progress markers must come from real timestamps/state, never static demo metrics. |
| 12 | OPlague + DAK | Add spatial previews only for data with a useful spatial model (device topology, workspace or supported 3D assets); keep a 2D fallback. |
| 13 | DAK | Shared spacing/radius tokens with strict and soft profiles and visual regression coverage. |
| 14 | Kavun / DAK | Smart crop is opt-in and local-first; preserve the original and expose a manual crop fallback. |
| 15 | DAK + MEMENTO | User-configurable home widgets with bounded refresh and explicit provenance for every displayed value. |

### 16–28 · Motion and interaction

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 16 | DAK | Shared motion primitives with duration/velocity bounds and reduced-motion fallback. |
| 17 | DAK | Shared-element transitions across list/detail/editor with focus restoration after navigation. |
| 18 | DAK mobile shell | Haptics only on supported devices and only for semantic actions; no-op cleanly on desktop. |
| 19 | DAK + MEMENTO | Optimistic state changes must show pending/failed/reverted states and preserve the canonical local record. |
| 20 | DAK + VentuSample | Optional UI sound set, muted by default, with preview and independent disable switch. |
| 21 | DAK | Honor OS and app-level reduced-motion settings across all transitions and animation loops. |
| 22 | DAK + MEMENTO | Geometry-matched loading placeholders; reserve image/text dimensions to prevent layout shifts. |
| 23 | DAK mobile shell | Back/forward gestures with conflict-free scroll handling and equivalent buttons for accessibility. |
| 24 | DAK + VentuSample | Snap-to-grid for movable widgets and supported arrangement blocks; expose exact coordinates/undo. |
| 25 | VentuSample | Render actions expose cancellable progress and a truthful queued/running/finished/failed state. |
| 26 | DAK | Retain scroll, selection and window geometry through orientation/scale changes. |
| 27 | DAK + Reaper Studio | Keyboard-accessible contextual preview, with action outcome shown before destructive execution. |
| 28 | MEMENTO + DAK | Reversible local actions use bounded undo history; irreversible transitions require explicit review. |

### 29–40 · Themes, customization and ergonomics

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 29 | DAK | Dark/light/contrast themes plus local-time schedule; test boundary and overnight schedules. |
| 30 | DAK | Workspace presets must apply a coherent, reversible set of panels/layout/accessibility preferences. |
| 31 | DAK + Reaper | Command palette and editable keymap; macro definitions remain declarative and permission-scoped. |
| 32 | DAK | Pinned app shortcuts and optional radial/mobile access surface. |
| 33 | DAK | Comfortable/compact/presentation density, including readable minimum hit targets. |
| 34 | DAK mobile shell | Left/right handedness and reach zones; retain logical reading order and keyboard equivalence. |
| 35 | MEMENTO | User-controlled quiet hours, prioritization and grouping from local records; no implicit push delivery. |
| 36 | VentuSample + MEMENTO | Named export presets with versioned fields, defaults and explicit overwrite behavior. |
| 37 | DAK + product owners | Central locale/format contract; app-specific plural rules and units covered by fixtures. |
| 38 | DAK | Keyboard, focus, contrast, screen-reader labels and text scaling audited as release gates. |
| 39 | DAK + MEMENTO | Guest/sandbox workspace uses a separate data root and explicit discard/keep decision. |
| 40 | DAK + MEMENTO | Versioned, schema-validated preference and workspace backup/import with migration tests. |

### 41–56 · AI and automation

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 41 | DAK + SAM | Agent sees only explicitly granted screen/context fields; write actions require a visible diff and operator approval. |
| 42 | Reaper + MEMENTO | Generate drafts/summaries into a new revision; retain original content and provenance. |
| 43 | Ynifed + MEMENTO | Search index over authorized local records; modalities are admitted only when their data adapter exists. |
| 44 | Ynifed | Dedup/category proposals are reviewable, reversible and never silently delete records. |
| 45 | Ynifed + SAM | Typed trigger/condition/action rules with dry-run, idempotency keys, bounded retries and an allow-listed action registry. |
| 46 | MEMENTO | Summarize long threads into decision/task/open-question records with source links and human verification. |
| 47 | MEMENTO + Ynifed | Next-step suggestions come from incomplete records and explicit rules; never mutate state merely because a suggestion was shown. |
| 48 | SAM / RVoid | Local/hybrid model routing requires capability match, explicit remote consent, data classification and budget checks. |
| 49 | MEMENTO + SAM | Every generated claim has source IDs, timestamp/model metadata and a reproducible calculation trail where applicable. |
| 50 | Reaper + Ynifed | Critique mode reports contradictions, missing evidence and risk factors as review findings, not unqualified truth. |
| 51 | Reaper + DAK | Translation retains glossary terms and keeps source text; show terminology changes for review. |
| 52 | DAK mobile | Speech capture is an opt-in platform adapter; show transcript, language and speaker-label confidence before saving. |
| 53 | SAM | Per-project model budgets, limits and usage receipts; default to no remote spend without consent. |
| 54 | Reaper + SAM | Versioned prompts/policies with diffs, reviewers and rollback. |
| 55 | DAK + SAM | One explicit AI-off setting disables AI adapters without disabling ordinary CRUD or local workflows. |
| 56 | DAK + SAM | Tools run through a least-privilege broker with per-tool capabilities, time/resource limits and audit records. |

### 57–68 · Offline, performance and resilience

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 57 | MEMENTO + VentuSample | Keep core reads/edits/generation local; clearly label optional remote dependencies. |
| 58 | MEMENTO | Typed three-way diff and user-selected conflict resolution; never silently choose a remote winner. |
| 59 | MEMENTO + Ynifed | Cursor-based bounded queries and pagination for large archives. |
| 60 | DAK | Prefetch only safe, low-cost assets; respect data saver, memory pressure and user settings. |
| 61 | MEMENTO + VentuSample | Retry queue with idempotency and bounded backoff for optional network adapters; offline core remains usable. |
| 62 | MEMENTO | Atomic saves, revision history and restore-by-fragment after validating revision identity. |
| 63 | MEMENTO | Present local/pending/synced/conflict states only when a real sync adapter exists. |
| 64 | MEMENTO + DAK | Crash-safe local persistence and startup recovery tests; never claim unsent local data is cloud-backed. |
| 65 | DAK + Reaper | Measure cold-start and cache hit rate; cache only rebuildable artifacts under bounded quotas. |
| 66 | DAK + Pytyliki | Redacted diagnostic bundle with consent, size limit and one-click local export. |
| 67 | MEMENTO + OPlague | Periodic integrity verification is bounded and read-only; repair requires an explicit restore path. |
| 68 | DAK + VentuSample | Pause heavy rendering/prefetch on battery saver, thermal pressure or memory pressure. |

### 69–77 · Privacy and security

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 69 | DuckID + DAK | Capability-based grants scoped by app/action/resource, expiry and revocation. |
| 70 | DAK | Visible, accurate indicators for active platform permissions; show only signals the host can actually observe. |
| 71 | DAK + MEMENTO | Private session avoids durable history/cache and clearly explains what remains outside the sandbox. |
| 72 | DuckID + DAK | Encrypt secrets at rest with OS-backed vault and require TLS for network transport; key lifecycle documented. |
| 73 | MEMENTO | User-controlled workspace export and verified deletion workflow; current implementation begins with RIFT backup/restore. |
| 74 | DuckID | Passkeys/biometric unlock, 2FA and session revocation through supported platform/provider APIs. |
| 75 | SAM + DAK | Rate limits and abuse controls should be server-side where accounts exist; avoid intrusive CAPTCHA as the default. |
| 76 | DuckID + SAM | Append-only user-visible security events for sessions, integrations and API credential lifecycle. |
| 77 | SAM + product owners | Subscription/trial cancellation and privacy controls are direct, clear and testable; no dark-pattern retention gates. |

### 78–90 · Collaboration, integrations and growth

| # | Owner | Implementation target / acceptance evidence |
|---:|---|---|
| 78 | DAK + MEMENTO | Realtime presence/comments only after an authenticated sync service exists; local mode must work independently. |
| 79 | DAK + DuckID | Share links require resource-level rights, expiry, revocation and optional password; no public-by-default content. |
| 80 | DAK | Deep-link routes validate scheme, target and permission before opening the intended workspace state. |
| 81 | SAM + each product | Versioned API/webhook contracts with signature verification, replay protection and rate limits. |
| 82 | MEMENTO + Ynifed | Import adapters report field mapping, skipped records, duplicates and reversible results. |
| 83 | Ynifed | Community templates carry schema/version/provenance and a safe preview before copy. |
| 84 | DAK | Interactive first-run tasks create disposable sample data and explain how to remove it. |
| 85 | DAK | Progressive disclosure is driven by user action and persisted per profile; advanced options remain discoverable. |
| 86 | SAM + DAK | Release notes link to runnable demos and disclose migration impact. |
| 87 | DAK | Feedback includes optional context/screenshot with preview, redaction and explicit send action. |
| 88 | SAM + product owners | Monetization is deferred until there is a real billing/support owner; any plan must disclose limits and cancellation terms. |
| 89 | DAK + Ynifed | Referral/share mechanics must deliver a real benefit to both parties and include abuse limits. |
| 90 | SAM | Product analytics are opt-in/consent-aware, respect DNT where applicable, minimize payloads and offer deletion/export. |

## Delivery sequence

1. **P0 — Trust and local control:** finish review of the two active PRs, verify builds, normalize accessibility, 4K/16:9 behavior and local backup/restore.
2. **P1 — Daily workflow:** move export presets and long-running progress into VentuSample; add Ynifed rule definitions with dry-run and allow-listed local actions; improve Reaper keymap/prompt versioning.
3. **P2 — Resilient multi-app platform:** typed conflict resolution, import adapters, diagnostic bundles, capability grants and genuine offline/sync state.
4. **P3 — Remote/agent features:** only after trusted identity, storage, service operations, consent, audit, rate limits and cost controls are reviewed. Realtime collaboration, AI writes, billing and public sharing are not inferred from a desktop prototype.

## Release gate

A feature is marked implemented only when its owning repository contains executable code, a relevant regression test, user-facing documentation and passing CI evidence. A mock screen, design inventory, TODO, plan evaluator or remote connector stub does not satisfy this gate. Every adapter must state its host capabilities and fail closed when permissions, provider state or evidence is missing.
