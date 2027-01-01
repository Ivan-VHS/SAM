# IVHS NEXTGEN 2027 — Unified Product System

**Status:** portfolio-wide visual and interaction contract  
**Version:** 1.0.0  
**Canonical token source:** [Reaper — IVHS Triad 22](https://github.com/Ivan-VHS/Reaper/blob/main/design-system/ivhs-color-system-v1.json)  
**Applies to:** product UI, desktop shells, websites, documentation, diagrams, launchers and release surfaces.

> One recognizable family. Eight distinct products. No competing brand palettes.

This standard supersedes earlier product-local **brand-accent** exceptions for new and refreshed interface work. It does **not** recolor semantic status indicators, measured data, audio waveforms, spectral plots, scientific visualizations, syntax categories, diagnostics or user-provided media. Existing legacy theme files remain in place as migration references until their consumers are safely moved.

## 1. The shared visual identity

The portfolio uses the existing **IVHS Triad 22** as its single brand palette. Do not introduce another product-brand hue.

| Role | Token | Value |
|---|---|---|
| Dark canvas | Obsidian Ink | `#050505` |
| Dark surface | Carbon Signal | `#141414` |
| Raised surface | Asphalt Core | `#1F1F1F` |
| Active surface | Graphite Slate | `#2E2E2E` |
| Light canvas | Bright Ivory | `#FCFBF7` |
| Light surface | Pure Chalk | `#FFFFFF` |
| Raised light surface | Alabaster Card | `#F2F2F0` |
| Primary brand signal | Solar Punch | `#FFE600` |
| Rare high-attention signal | Acid Volt | `#F7FF00` |
| Warm hover | Warm Ochre | `#E09F00` |
| Soft selection | Lemon Mist | `#FFF9B0` |
| Structural border | Iron Fog / Silver Hairline | `#4A4A4A` / `#D4D4D4` |

Use semantic tokens (`page`, `surface`, `surfaceRaised`, `text`, `textSecondary`, `muted`, `border`, `accent`, `focus`) rather than copying hex values into components. Primary yellow actions always use near-black text. Yellow is a focused signal, not a large decorative fill or body-text color.

### Brand versus semantic color

Brand chrome is monochrome with Solar Punch as the single accent. Product state is separate:

- Success, warning, error, critical and information retain their semantic status-provider colors and explicit labels/icons.
- A status is never communicated by color alone.
- Waveforms, spectrograms, spectrum graphs, hardware readings, proof plots, syntax, diagnostic severity and imported media preserve their domain-specific meaning.
- A legacy product hue may remain in a compatibility adapter during migration, but it is not a new brand accent and must not spread to newly built UI.

## 2. Surface, geometry and layout

| Element | Shared rule |
|---|---|
| Base grid | 8 px; spacing scale: 4, 8, 12, 16, 24, 32, 40, 48 px |
| Window radius | 20 px |
| Card/panel radius | 16 px |
| Control radius | 10 px |
| Pill | Fully rounded only for compact status/choice controls |
| Interactive target | At least 44 × 44 CSS px where practical |
| Focus indicator | Clearly visible 2 px outline; never hover-only |
| Elevation | At most 3 visible levels per viewport |
| Glass | At most one restrained layer, only for navigation/ephemeral overlays |
| Data surfaces | Opaque, stable and high contrast; no blur behind text, tables, code or plots |

Build clean, generous, bento-like workspaces with a clear primary task. Keep borders thin, shadows low-contrast and surfaces mostly matte. Avoid visual noise: no permanent glow, shimmer, parallax, animated wallpaper, faux hardware, oversized shadows or decoration that resembles a control but does nothing.

Desktop and touch layouts share tokens, not forced geometry. Desktop may use a top bar and persistent side rail; mobile uses reachable navigation, safe-area insets and touch-sized controls. Reflow content instead of shrinking text or hit targets.

## 3. Typography and iconography

- **Headings / product voice:** Manrope, with a system sans fallback.
- **Body / controls:** Inter, with Noto Sans and system UI fallbacks for broad Cyrillic and multilingual coverage.
- **Code / telemetry / aligned numbers:** IBM Plex Mono or the platform monospace stack.
- **Editorial exceptions:** a readable text serif may be used for long-form research or lessons, never for dense controls.
- Use a compact type scale with clear hierarchy; avoid mixing several display families on one screen.
- SVG icons use a 24 px grid, 1.5 px stroke, consistent caps and joins, and accessible names when they are actionable.

Do not bundle or download font files solely to satisfy the design system. Use locally available or system-provided fonts and graceful fallbacks.

## 4. Motion and feedback

| Motion role | Duration |
|---|---:|
| Fast feedback | 120 ms |
| Standard transition | 180 ms |
| Spatial transition | 240 ms |
| Reduced motion | 0 ms |

Motion must be interruptible, functional and non-blocking. Respect both system and in-app reduced-motion settings. Every interactive component defines its real hover, focus, pressed, selected, disabled and loading states. Never make a state appear available when the underlying capability is not implemented.

## 5. Shared product shell

Where a product needs an application shell, use the same information architecture:

1. **Identity bar:** product mark, current workspace/context and one global entry point (search or command palette).
2. **Navigation:** stable locations with text labels at normal widths; compact icon mode only with tooltips and accessible names.
3. **Work canvas:** one clear page title, concise context and a single primary action.
4. **Content groups:** consistent cards, tables, split panes and bento layouts; dense data stays aligned and scannable.
5. **Status area:** real system or task state with text and icon, never decorative fake telemetry.
6. **Command surface:** searchable actions with keyboard navigation and visible shortcuts where supported.

Do not force products with fundamentally different workflows into identical screens. Reuse components and token contracts; let each product choose its own composition.

## 6. Product character map

Each product stays recognizable through its workflow, icon, layout metaphor and content—not a separate accent hue.

| Product | Signature | Visual emphasis |
|---|---|---|
| **Reaper** | Flow Foundry | Editor-first precision, compiler stages, graph/flow navigation, monospaced diagnostics |
| **Pytyliki** | Silicon Workbench | Instrument panels, hardware evidence, diagnostic tables and compact technical readings |
| **OPlague** | Evidence Inspection Bench | Device topology, driver inventory, provenance and explicit inspection/approval boundaries |
| **VentuSample** | Signal Atelier | Track lanes, timeline, mixer, transport and sample-generation workflow; preserve all audio-domain colors |
| **Duck / Mora** | Quiet System Shell | Desktop surfaces, window geometry, launcher, dock and clear system state; the OS name is **Duck** |
| **Kaskad** | Research Atlas | Paper-like reading canvas, formal notation, proof/claim hierarchy and reproducible evidence |
| **SAM** | Queue Control | Pull-request flow, eligibility gates, dependency graph and reviewable queue state |
| **Kungen** | Dojo Study | Editorial lessons, technique diagrams, progression and clear separation of curriculum from supplementary material |

## 7. Documentation and release presentation

All repositories use the same public-facing rhythm:

- A clean 16:9 hero image or diagram with one product identity.
- Product name plus a one-sentence explanation of what actually works.
- A small, purposeful badge set (CI, release, security only when the workflow/state exists).
- Short feature groups with implementation status stated honestly.
- Screenshots with consistent framing and real application states.
- Consistent README section order: Overview → Capabilities → Screenshots → Build/Run → Architecture → Security → Contributing → License.
- Keep localized README files aligned with the canonical English structure; do not let language variants claim different capabilities.

Do not use badges, animated banners or screenshots to imply a shipped binary, online service, kernel capability or integration that does not exist.

## 8. Accessibility, trust and performance gate

- Normal text contrast meets WCAG AA (4.5:1); large text and meaningful UI boundaries meet their applicable contrast threshold.
- Keyboard focus is visible and stable; screen-reader semantics and labels are required.
- Color is never the only status or selection signal.
- Reduced motion and reduced transparency are respected.
- No remote font dependency or heavy visual effect on a critical workflow.
- UI threads do not block on animation, rendering or network work.
- Loading, empty, unavailable, error and success states describe the real system state.
- Preserve public APIs, file formats, command IDs, automation contracts, input behavior and native platform conventions.

## 9. Migration rules

1. Treat the Reaper Triad 22 JSON as the canonical token source; keep repository copies synchronized.
2. Inventory every product-local brand hue and map it to the closest semantic Triad role. Do not bulk-replace colors in code or data.
3. Change brand chrome first: shell, navigation, buttons, cards, site and documentation.
4. Keep semantic status and domain-data colors unchanged.
5. Migrate native surfaces through their real toolkit/theme provider; do not add a CSS-only facade that leaves native controls mismatched.
6. Compare dark and light themes, keyboard states, reduced motion, narrow widths and 4K/200% scaling.
7. Run existing build, tests, accessibility checks and desktop smoke tests before claiming implementation complete.
8. Keep legacy theme files until all consumers are migrated and compatibility is proven.

**Acceptance:** one brand palette across the portfolio; each product remains recognizable; no loss of status/data meaning; no accessibility or workflow regression. This file defines the target contract—it is not a claim that every screen has already been migrated.
