# UTKA Unified UI/UX 2026 — SAM Control Plane

**Product:** SAM Control Plane  
**Purpose:** Safe auto-merge policy, repository eligibility and merge-queue planning.  
**Status:** canonical design contract and product UX inventory; this file is not proof that every listed surface is implemented.  
**Scope:** desktop, responsive, documentation and supported host surfaces in this repository.

## 1. Unified direction

Use the shared UTKA technical shell. Treat CI state, approval state and merge eligibility as evidence, not decorative status cards; fail closed on missing or ambiguous facts.

All products share one interaction grammar: clear task-first hierarchy, visible state, predictable navigation, honest progress, progressive disclosure, reusable components, keyboard access, high-DPI behavior and restrained motion. The shared language is modern technical editorial design: precise grids, quiet surfaces, sharp typographic hierarchy, fine borders, purposeful density and one focused accent rather than decorative noise.

The same component rules apply portfolio-wide, but the product is not forced into the same screen layout. An editor remains an editor, an evidence inspector remains read-only, a mathematical reader remains editorial, an audio workstation remains a production surface, and KUNGEN remains a learning system.

## 2. Source consolidation and precedence

The following earlier work has been reviewed and consolidated into this contract. Existing source documents remain available for detailed requirements and historical traceability:

- README.md (canonical merge gate, fail-closed policy and configured GitHub adapter)
- design-system/typography-v1.json
- shared IVHS Triad 22 and UI/UX 40026 principles

**Precedence when sources disagree:**
1. Product semantics, data contracts, safety/privacy boundaries and actual implementation evidence.
2. The existing 40026 interaction/accessibility requirements and this unified component contract.
3. Shared semantic tokens: IVHS Triad 22 and UTS-30 where already adopted.
4. Product-owned brand and data-visualization semantics.
5. Optional material/atmosphere profiles such as Imperial Noir, Mora Amber, Editorial Shell and other visual references.

The older visual documents are profiles or detailed adapters, not permission to create competing button, navigation, spacing, focus or motion rules. Their useful patterns are retained; incompatible decorative palettes are not stacked together. Existing code and tests remain the source of truth for implementation status.

## 3. Shared visual foundation

- **Palette:** use the repository's canonical semantic token source. In the UTKA technical shell, use the IVHS Triad 22 black/white/yellow system. Product-owned semantic accents (for example Kaskad research identity and KUNGEN brand identity) remain intact where explicitly defined.
- **Typography:** follow UTS-30. Default interface face: Inter; technical/editorial controls: IBM Plex Sans; code and IDs: JetBrains Mono / IBM Plex Mono; long research reading may use Literata or PT Serif. Decorative/script families are restricted to short identity artwork, never controls or body text.
- **Geometry:** 4 px base scale; preferred spacing steps 4, 8, 12, 16, 24, 32 and 48 px. Use 8 px as the common layout rhythm.
- **Targets:** 40–44 logical px for frequent desktop actions; 44 px minimum where practical for touch controls and 48 dp for touch-first surfaces. Dense data rows may be smaller only when still legible and operable.
- **Surfaces:** stable opaque panels for source code, logs, measurements, formulas, waveforms, evidence and tables. Translucency is optional shell chrome only and always has an opaque fallback.
- **Composition:** one primary task surface, one contextual inspector, and secondary navigation/tools that can collapse. Remove zones that do not serve this product.

### Semantic roles

Use named roles rather than scattered literal values: `page`, `surface`, `raised`, `text`, `secondary`, `muted`, `border`, `brand`, `onBrand`, `focus`, `selection`, `success`, `warning`, `error` and `info`. Status always has text/icon/shape alongside colour. Yellow is a focused brand/action signal, not long-form body text. Text on yellow is dark ink.

## 4. Shared interaction grammar

- Persistent context: product identity, current workspace/object, scoped search or command entry and genuine session state.
- Primary work surface: owns the largest area and keeps the next useful action obvious.
- Context inspector: selected-object facts, provenance, units, status and help.
- Action row: a small set of contextual actions next to the object they affect.
- Filter/view strip: visible scope and selected filter; preserve query during navigation.
- Dialog: clear title, concise consequence, primary and cancel actions, safe Escape behavior and focus restoration.
- Feedback: acknowledge a local action immediately; announce completion only after the operation has actually completed.
- Empty/loading/stale/partial/failed/success states are distinct; no simulated backend state, telemetry or completion.
- Destructive or irreversible actions state scope and consequence, and provide undo/recovery where the data model supports it.

## 5. Accessibility, motion and performance

- Meet WCAG 2.2 AA contrast targets: 4.5:1 normal text and 3:1 large text and essential non-text control boundaries; aim higher for sustained reading.
- Full keyboard operation, visible focus distinct from hover/selection, meaningful accessible names, label/control associations and logical focus restoration are required.
- Test 100%, 125%, 150% and 200% scaling, narrow windows, localization expansion and keyboard-only workflows.
- Respect high contrast, text scaling and OS reduced-motion preferences. Colour, motion and hover are never the only state cue.
- Motion budgets: acknowledgement 0–40 ms; hover/focus 80–140 ms; pane transition 160–240 ms; context transition 260–380 ms. Reduced Motion removes spatial movement and caps retained fades at 80 ms.
- Eco mode suppresses nonessential refresh, particles, blur and ambient effects. No perpetual animation, flashing or decorative parallax in precision workflows.
- Presentation code never enters DSP, benchmark, driver inspection, kernel, compiler, queue-policy, proof-validation or other domain-critical worker paths.
- Do not recolour measured values, audio waveforms, spectral plots, syntax meaning, mathematical proof status or security severity as brand decoration.

## 6. Product UX inventory — 50 surfaces and interaction patterns

This is the product-specific design backlog and acceptance map. Each item is a UX contract to implement or verify against the real product; it is not a claim of current runtime availability.

| # | Surface / pattern | UX contract |
|---:|---|---|
| 01 | **Fleet overview** | Show only repositories present in the explicit configured allow-list and the last successful query time. |
| 02 | **Repository selector** | Require explicit repository selection and display owner/name and default branch. |
| 03 | **Allow-list editor** | Preview additions and removals; reject free-form untrusted PR targets. |
| 04 | **Repository detail** | Show detected merge methods, rulesets and relevant configuration provenance. |
| 05 | **Pull-request inbox** | List open PRs with draft state, base/head refs and update time. |
| 06 | **PR detail workspace** | Separate title, author, changed files, checks, reviews and policy findings. |
| 07 | **Eligibility checklist** | Show each canonical gate with pass, fail, pending or unknown state. |
| 08 | **Draft-state gate** | Prevent draft PRs from entering the merge request path. |
| 09 | **Title policy validator** | Evaluate the configured Conventional Commits title form and show the exact failure. |
| 10 | **Required-check matrix** | List required checks and their latest real run/result identity. |
| 11 | **Check completeness gate** | Treat missing, cancelled, skipped or ambiguous check data as non-pass. |
| 12 | **Human approval gate** | Show required and received approvals with reviewer and freshness details. |
| 13 | **Review-thread gate** | Expose unresolved review threads and link to their locations. |
| 14 | **Blocking-label gate** | List labels that block queue eligibility and their policy source. |
| 15 | **Merge-method chooser** | Offer only repository-allowed merge methods and explain the chosen policy. |
| 16 | **Eligibility summary** | Generate a concise reason list; never collapse unknown state into success. |
| 17 | **Policy explanation** | Show the rule and source record behind every allow or deny decision. |
| 18 | **Dry-run planner** | Compute the proposed request without performing a network-side mutation. |
| 19 | **Speculative queue view** | Visualize planned queue order and dependencies without claiming GitHub has accepted them. |
| 20 | **Queue capacity panel** | Show real local planning limits and provider queue information separately. |
| 21 | **Dependency graph** | Display affected-repository or test dependencies from configured graph evidence. |
| 22 | **Predictive test-impact view** | Label predictions as estimates and link to the change-to-test evidence. |
| 23 | **Risk review panel** | Show risk factors and missing evidence without auto-approving a PR. |
| 24 | **Auto-merge request action** | Request GitHub auto-merge only after all configured policy gates pass. |
| 25 | **Request acknowledgement** | Distinguish local request submission from GitHub acceptance and eventual merge. |
| 26 | **Merge status tracker** | Display provider-confirmed queued, blocked, merged or failed states with timestamps. |
| 27 | **Force-push policy view** | Show repository permission and SAM policy separately; do not perform force-push. |
| 28 | **Branch protection/ruleset view** | Display fetched ruleset data and mark unavailable administration fields. |
| 29 | **Conflict state** | Show merge conflict or stale head evidence and require a fresh evaluation. |
| 30 | **Commit/head identity** | Pin every policy decision to PR head SHA and refresh when the head changes. |
| 31 | **Audit event stream** | Append timestamped evaluations, requests and outcomes with actor/source. |
| 32 | **Operation receipt** | Record repository, PR, head SHA, policy version and provider response. |
| 33 | **Retry controls** | Retry read/query operations safely; mutations require fresh gate evaluation and idempotency. |
| 34 | **Failure taxonomy** | Separate provider error, missing credentials, invalid config and policy rejection. |
| 35 | **Credentials status** | Show whether the GitHub adapter is authenticated without exposing token material. |
| 36 | **Configuration validator** | Validate repo allow-list, merge policy and language adapter settings before execution. |
| 37 | **Cross-language status** | Report test/compile evidence for each adapter independently. |
| 38 | **Policy source viewer** | Open the canonical Reaper policy contract and matching fixtures. |
| 39 | **Queue history** | Filter prior attempts and outcomes without rewriting audit records. |
| 40 | **Search and filters** | Search repositories, PR numbers, status and policy reason with explicit scope. |
| 41 | **Notifications panel** | Show actual provider or local event records only; no assumed webhook feed. |
| 42 | **Theme and density settings** | Persist local appearance and table-density preferences separately from policy state. |
| 43 | **Keyboard navigation** | Support table navigation, row actions, dialog flow and shortcut discovery. |
| 44 | **Accessible status model** | Pair icons and colors with text and accessible names for every gate. |
| 45 | **High-DPI and responsive layout** | Preserve readable queue tables and inspector detail at 200% scaling. |
| 46 | **Reduced motion and Eco** | Replace moving queue transitions with stateful static updates. |
| 47 | **Permission boundary panel** | Explain which actions are read-only and which call the GitHub adapter. |
| 48 | **Human override record** | Require explicit, auditable approval paths where policy permits; never bypass repo rules. |
| 49 | **Safe empty state** | Explain when no repositories or eligible PRs are configured instead of implying a healthy fleet. |
| 50 | **Operator handoff** | Export a concise evidence bundle for human review before risky policy changes. |

## 7. Product architecture boundary

The shared design system owns presentation tokens, layout, navigation, interaction states, accessibility and motion. Product code owns domain state, validation, execution, data provenance, permissions and persistence. Theme changes must never alter application behavior or protocol meaning.

Where a feature needs a native compositor, device provider, background service, remote API, audio engine, compiler or privileged broker, the UI must show a maturity label and must not imply that the missing backend exists. Keep labels such as **Implemented**, **UI preview**, **Backend**, **Policy only**, **Native gate**, **Planned** and **Unsupported** explicit and evidence-backed.

## 8. Definition of Done

A UI/UX change is ready only when:
- The component uses semantic tokens and the shared spacing/type scale.
- Normal, hover, pressed, selected, disabled, focus, error and warning states are defined.
- Keyboard-only and screen-reader names are checked.
- Text and control contrast meet the stated thresholds in every supported theme.
- 200% scale, narrow layout and localization are reviewed.
- Reduced Motion and Eco paths preserve all state information.
- Loading, empty, partial, stale and failure states are truthful.
- Domain data, deterministic behavior, execution semantics and permissions are unchanged.
- Automated tests and manual platform smoke checks are recorded separately.
- The actual implementation status is updated; a design document alone does not mark a feature complete.

## 9. Maintenance

This file is the repository's single entry point for the 2026 unified UI/UX contract and its 50-pattern product inventory. Preserve linked detailed source documents; update this file when their reusable patterns are adopted or superseded. Do not add another competing palette or component canon without updating the shared source and validating all affected adapters.
