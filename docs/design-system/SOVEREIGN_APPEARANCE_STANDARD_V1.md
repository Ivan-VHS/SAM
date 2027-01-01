# Sovereign — Unified Application Appearance Standard

**Standard ID:** SIS-UI-001  
**Version:** 1.1.0  
**Status:** Normative / default for all ecosystem applications  
**Canonical tokens:** sovereign.tokens.v1.json  
**Web adapter:** sovereign-theme.css

## 1. Purpose and authority

Sovereign is the shared visual and interaction language for every application in the ecosystem. It is not a skin to paste over unrelated products: it is the common system for layout, typography, color semantics, navigation, component states, accessibility, and truthful presentation of application state.

This standard is the single normative source for application appearance. Existing palette, theme, typography, and layout files remain available as implementation assets, but are subordinate adapters. They must map to Sovereign semantic tokens; they must not introduce a competing global shell, generic button language, or unrelated status colors. Do not delete useful legacy assets during migration.

The rule is consistent patterns, not identical screens. Every product retains its own purpose and specialist workspace while sharing the same design grammar.

## 2. Non-negotiable principles

1. **Visual honesty.** Every metric, status, progress indicator, and notification must represent real state. No fake loaders, fabricated telemetry, decorative counters, or success states before an operation has succeeded.
2. **Functional depth.** Every visible control has a real action, a clear disabled state, and a result that can be understood. A control with no implementation is not shown as active.
3. **One interaction language.** Navigation, search, command palette, focus behavior, shortcuts, notifications, forms, and diagnostics behave consistently across applications.
4. **Domain adaptation.** A compiler may prioritize code and diagnostics; a system tool may prioritize live metrics; a creative tool may prioritize waveforms and controls. Shared chrome and interaction rules remain stable.
5. **Maximalist visual expression.** Use deliberate visual abundance: layered depth, rich material surfaces, dimensional illustration, expressive typography, confident color, crafted iconography and meaningful ornament. Never default to minimalist, flat, empty or schematic treatment. Preserve hierarchy, contrast, task clarity and accessibility; maximalism is not uncontrolled clutter.
6. **User sovereignty.** Data remains inspectable and exportable. Destructive or irreversible actions are explicit and confirmable. Privacy and local control are first-class.

## 3. Core visual language

### 3.1 Color roles

Use semantic roles rather than hard-coded colors inside components. The canonical dark palette is:

| Role | Token | Value | Usage |
|---|---|---|---|
| Canvas | color.canvas | #0A0A0A | Application background |
| Surface | color.surface | #1A1A1A | Main panels and sidebars |
| Raised surface | color.surfaceRaised | #2A2A2A | Selected/raised controls and cards |
| Border | color.border | #383838 | Crisp layered edges and material separation |
| Primary text | color.textPrimary | #FFFFFF | Main content and headings |
| Secondary text | color.textSecondary | #8A8A8A | Metadata and supporting labels |
| Primary accent | color.accentPrimary | #D4AF37 | Main action, focus, selection, key emphasis |
| Creative accent | color.accentCreative | #6B46C1 | Domain-specific audio/creative visualization only |
| Success | color.success | #16A34A | Confirmed successful state |
| Warning | color.warning | #F97316 | Actionable warning / degraded state |
| Error | color.error | #DC2626 | Failed or critical state |
| Information | color.info | #3B82F6 | Neutral informational state |

Gold is the only global brand/action accent. Purple is reserved for creative-domain data and controls; it must not become a competing global primary color. Blue may be used for informational data states, not as a second global brand. Status must never be communicated by color alone: pair color with text, icon, or shape.

Do not introduce a different global palette per repository. Product-specific identity may appear in a logo, illustration, waveform, or specialist visualization while the application shell and common controls retain the core palette.

### 3.2 Typography

- UI family: Inter, then platform-native sans-serif (Segoe UI, SF Pro, Noto Sans, or equivalent).
- Technical family: JetBrains Mono, Fira Code, Cascadia Code, then platform monospace.
- Sizes: display 32 px; section heading 24 px; body 16 px; secondary/body-small 14 px; metadata 12 px.
- Use monospace only for code, logs, identifiers, addresses, numeric telemetry, and technical values.
- Use stable weight hierarchy for reading, with expressive editorial display typography for major visual anchors. Avoid long all-caps paragraphs and uncontrolled bolding.
- Never reduce essential UI text below 12 px. Allow user scaling without clipping.

### 3.3 Geometry and spacing

- Base layout grid: 8 px. Primary spacing steps: 8, 16, 24, 32, and 48 px.
- Standard shell, card, input, and button corner radius: 4 px.
- Treat spacing as breathing room inside a rich composition; pair it with purposeful frames, layered surfaces, material contrast and detail rather than using emptiness as an aesthetic.
- Functional glyphs remain crisp at 16/24/32 px; expressive pictograms and feature artwork use complete forms, depth and product-specific details. Thin line-only iconography must not substitute for illustration.
- Default desktop sidebar: 240 px expanded / 48 px compact. Default top bar: 56 px.
- Build a layered, task-first composition: the primary task stays dominant while meaningful supporting context remains visually developed and easy to scan.

## 4. Shared application shell

All full desktop applications use the same shell grammar:

1. **Sidebar:** product mark, primary navigation groups, clear active-section state, compact mode, and predictable collapse behavior.
2. **Header:** current workspace or breadcrumbs, global search/command entry, notifications, and application-level actions. Header height is 56 px.
3. **Workspace strip (when useful):** open documents, projects, or workspaces with visible dirty/saved/error state. Omit it when it adds no value.
4. **Main workspace:** one clear primary task surface, with supporting panels docked around it only where the task benefits.
5. **Diagnostics/status region:** build output, event log, task progress, or contextual status. It may be docked or hidden, but must remain discoverable.

Global interaction conventions:

- Ctrl+K: command palette / global command search.
- Ctrl+B: collapse or expand the sidebar when the platform does not reserve the shortcut.
- Esc: dismiss the topmost transient surface or cancel the current non-destructive interaction.
- Right-click: contextual actions relevant to the selected object.
- Keyboard focus is always visible. Shortcuts are shown in tooltips or command lists.
- Notifications are actionable, deduplicated, and dismissible; critical failures remain in the diagnostics/history view.

Do not force IDE tabs, a sidebar, or a floating panel into a utility. When a shell is useful, render it with expressive product character and dimensional detail; never flatten it solely to appear minimalist.

## 5. Components and states

Every application uses consistent behavior for these shared components:

- Buttons: primary, secondary, tertiary, danger; states default, hover, pressed, focus-visible, disabled, loading.
- Inputs: consistent labels, hints, validation messages, keyboard behavior, and error association.
- Cards and panels: consistent title/action placement, padding, border, and empty state.
- Tables and lists: sorting/filtering when meaningful, stable row selection, clear empty/loading/error states, and virtualization for large datasets.
- Tabs: one active indicator, keyboard traversal, and an explicit dirty/error marker where applicable.
- Toasts: concise non-blocking feedback; critical or persistent errors must also be present in diagnostics.
- Dialogs: reserved for decisions requiring focus; state the consequence and provide a safe cancel path.
- Charts/heatmaps/gauges: show units, time window, source, freshness, and exact values on inspection.

A loading indicator appears only while work is actually in progress. A success notification appears only after confirmed success. An error includes a human-readable explanation, a stable machine-readable code where available, and a next action when one exists.

## 6. Domain profiles

The same shell and semantic tokens adapt to the product's main task:

- **Developer tools / compilers:** editor and project tree lead; diagnostics, AST/IR, terminal, and build output are supporting surfaces. Use technical monospace for code and precise status markers.
- **System tools / monitoring:** metrics, process trees, heatmaps, and event timelines lead. Show units, sampling interval, freshness, and thresholds; distinguish warning from critical.
- **Creative tools / audio and graphics:** waveform, timeline, pad grid, mixer, spectrogram, and effect chain lead. Purple may identify creative data/control domains; transport state, latency, clipping, and recording state must remain legible.
- **Desktop shell / launcher:** application navigation, workspace switching, command palette, notifications, and system state lead. Avoid turning the desktop into an analytics dashboard by default.
- **Build / automation tools:** pipeline graph, task queue, execution history, logs, artifacts, and recovery actions lead. Distinguish queued, running, retrying, blocked, failed, and completed states.

A domain accent may be used inside its specialist visualization; global primary actions, focus rings, navigation selection, and status semantics remain Sovereign.

## 7. Responsive behavior

Use these breakpoints as defaults, adapting them to the platform:

- Mobile: below 768 px — one primary column, sidebar becomes an overlay or compact navigation, secondary panels become drawers.
- Tablet: 768–1024 px — compact navigation and a reduced number of simultaneous panels.
- Desktop: above 1024 px — full shell and resizable panels.
- Wide: above 1440 px — additional workspace width, not uncontrolled stretching of text or controls.

At every size, preserve the primary task, visible focus, readable labels, and access to secondary actions. Never hide a critical action solely because the viewport is small.

## 8. Motion and performance

- Micro-interactions: 150 ms.
- Panel and tab transitions: 300 ms.
- Major workspace transitions: up to 500 ms, only when they clarify navigation.
- Use ease-out for entry, ease-in for exit, and ease-in-out for state transitions.
- Respect reduced-motion preferences and provide non-animated state feedback.
- Render visual telemetry at a stable UI cadence (normally no more than 60 fps), independently of the sampling or backend update rate.
- Virtualize large lists, avoid needless layout shifts, and keep interactions responsive under load.

## 9. Accessibility and truthful data

- Target WCAG 2.2 AA for web surfaces and equivalent platform accessibility for native applications.
- All operations must be usable by keyboard; controls require accessible names and predictable focus order.
- Do not use color as the sole status carrier. Maintain readable contrast, scalable text, and sensible hit areas.
- Every live metric includes a unit, source/context, update time or freshness, and a defined unavailable/stale state.
- Empty, offline, stale, loading, partial, and failed states are designed explicitly; never disguise them as success.
- Destructive actions are clearly named and have a reversible path or confirmation where practical.

## 10. Implementation and migration rules

1. Read the existing UI architecture before changing it. Preserve working functionality and native platform conventions.
2. Load semantic values from sovereign.tokens.v1.json or an equivalent generated adapter; do not scatter hex values through components.
3. For web surfaces, use sovereign-theme.css as the reference adapter. For Qt, Tk, Win32, and other native surfaces, map the same semantic tokens to native brushes, styles, resources, and metrics.
4. Keep the product's specialist layout. Replace only competing global shell, typography, generic controls, spacing, and status semantics.
5. Keep legacy theme files where useful, but mark them as adapters or legacy variants and ensure they resolve to Sovereign semantic roles.
6. Do not add a framework, runtime dependency, or network requirement solely to apply the visual standard.
7. Do not claim adoption is complete until the app's actual runtime UI loads the new tokens and passes the conformance checks.

## 11. Release conformance checklist

A product is Sovereign-conformant when all applicable checks pass:

- [ ] Uses the canonical canvas, surface, text, accent, and status roles.
- [ ] Uses the shared typography scale, spacing rhythm, radii, and icon sizing.
- [ ] Has coherent navigation, search/command behavior, keyboard shortcuts, and focus states.
- [ ] Shared controls expose all required interaction states and perform real actions.
- [ ] Loading, empty, offline, stale, success, warning, and failure states are honest and distinguishable.
- [ ] Specialist workspace is optimized for the product's primary job.
- [ ] Layout is usable at mobile, tablet, desktop, and wide sizes supported by the product.
- [ ] Keyboard and accessibility checks pass; reduced-motion is respected.
- [ ] No fake telemetry, decorative controls, dead buttons, or misleading status indicators remain.
- [ ] Screenshots and interaction tests are reviewed after the UI is wired to the tokens.

**Adoption status must be recorded honestly:** documented, tokens-integrated, runtime-integrated, or conformant. Adding this document alone means documented, not conformant.


## 12. Maximalist artistic conformance

The [Maximalist Art Direction Standard](MAXIMALIST_ART_DIRECTION_V1.md) is normative for every user-facing visual surface and supersedes any conflicting minimalist, flat-placeholder or schematic visual direction. Maximalism is the default: rich composition, meaningful detail, dimensional form, material presence, expressive typography, layered visual depth and finished subject-specific artwork.

Do not represent people with primitive vector figures, generic silhouettes or line-only placeholders. Do not substitute empty abstraction or a flat plane for a scene with perspective, volume, lighting and context. Use vector/SVG formats when appropriate for detailed artwork, technical diagrams, logos and functional glyphs; do not use them to reduce expressive subjects to primitive geometry.

Keep visual richness purposeful. Preserve legibility, data truthfulness, keyboard access, responsive behavior, reduced-motion support, runtime performance and each product's domain identity. A document update alone does not prove that a runtime interface or asset set has been visually migrated.
