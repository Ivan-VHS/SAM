# Complete Screen & Surface Visual Standard v1

Status: normative ecosystem UI standard
Date: 2026-12-23
Applies to: every interactive application, desktop shell, settings surface, catalog, panel, dialog, window and work screen in this repository.

## 1. Intent

Every shipped UI surface must feel intentionally designed, visually current, coherent with the IVHS identity and complete at its real working states. A polished landing screen does not compensate for unfinished settings, empty catalogs, modal dialogs, context menus, inspectors, secondary windows or error states.

The standard unifies visual grammar, not product identity. Each application keeps its own workflow, information architecture, density and signature accent treatment while inheriting shared tokens, typography, spacing, controls, focus behavior and quality gates.

For the operating-system product, always use the product name **Duck**. Mora is the desktop shell and windowing experience.

## 2. Existing identity and composition

Use the repository's existing IVHS Triad 22 semantic tokens as the source of truth. Do not introduce a competing brand palette.

- Dark foundation: Obsidian Ink `#050505`, Pitch Black `#0A0A0A`, Carbon Signal `#141414`, Asphalt Core `#1F1F1F`, Graphite Slate `#2E2E2E`.
- Light foundation: Bright Ivory `#FCFBF7`, Paper Snow `#FAFAFA`, Pure Chalk `#FFFFFF`, Alabaster Card `#F2F2F0`.
- Accent: Solar Punch `#FFE600`; Acid Volt `#F7FF00` is a rare signal, not a second everyday accent.
- Supporting tones: use the semantic border, muted, selection and warning tokens already defined in `ivhs-color-system-v1.json`.

Composition target: 55–65% calm light surfaces, 20–30% dark structure and 5–15% yellow accents. Dark-first product modes may invert the surface balance while keeping the same semantic contrast. Yellow is for active navigation, focused controls, primary actions, selected states and important signals—not paragraphs, large backgrounds or every border. Text on yellow must be near-black; never white. Preserve original media, waveforms, charts and user content.

## 3. Shared visual language

- Layout: an 8-point spacing rhythm with consistent 4-point optical corrections; stable alignment, deliberate whitespace and clear reading order.
- Geometry: calm, purposeful corner radii; one coherent radius scale for controls, cards, dialogs and windows. Avoid stacks of nested rounded cards.
- Elevation: use restrained borders and shadows to establish hierarchy. Glass and blur are limited to overlays where they improve separation.
- Typography: use the repository typography system. Strong page title, compact section labels, legible body text, quiet metadata and tabular numerals for measurements. Avoid tiny all-caps labels for primary content.
- Icons: one coherent icon family, consistent stroke/filled treatment and baseline alignment. Icons must have labels or accessible names where meaning is not obvious.
- Motion: short, purposeful transitions for opening, focus, selection and feedback. Respect reduced-motion preferences; do not animate layout continuously.
- Density: provide comfortable default density plus compact density for expert workflows without shrinking hit targets below usable size.
- Responsive behavior: preserve hierarchy from narrow windows through 16:9 and 4K workspaces. Do not simply stretch a desktop grid across every size.

## 4. Required surface inventory

Every application must inventory and visually complete every applicable surface below. Mark a surface not applicable only when the product genuinely has no such workflow.

1. **Workspace / home:** start state, recent work, primary actions, status summary, shortcuts and empty first-run experience.
2. **Navigation:** global bar, side rail, tabs, breadcrumbs, app switcher, dock/taskbar, workspace switcher and navigation collapse states.
3. **Catalogs and libraries:** browse/list/grid modes, category filters, search, sort, pagination or virtualized lists, item metadata, selection, preview, details and no-results state.
4. **Working screens:** primary editor/workbench, canvas, timeline, terminal, data view, inspector and supporting tool panels where applicable.
5. **Settings:** section navigation, grouped preferences, descriptions, controls, reset/default behavior, unsaved changes, validation and confirmation.
6. **Windows and panels:** title bars, active/inactive states, resize affordances, minimize/restore/close, split panes, drawers, floating inspectors and constrained placement.
7. **Dialogs and menus:** modal, confirmation, destructive action, context menu, command palette, tooltip, popover, dropdown, color picker and file/folder selection surfaces.
8. **Data and feedback:** tables, cards, charts, logs, notifications, toasts, progress, validation, warnings, errors, success, offline/unavailable and permission-denied states.
9. **Account and help surfaces:** profile/session, shortcuts, documentation, onboarding, about, diagnostics and support entry points where present.

Every surface must be checked in default, hover, focus, pressed, selected, disabled, loading, empty, success, warning and error states as applicable. Do not fabricate states or capabilities the implementation does not provide.

## 5. Component quality requirements

- Buttons: clear primary/secondary/tertiary hierarchy; destructive actions are visually distinct and require confirmation when irreversible.
- Inputs: persistent labels, helpful hints, visible validation, keyboard focus and non-color-only error cues.
- Selects and filters: selected values remain readable; clear/reset behavior is discoverable.
- Tables and lists: readable headers, aligned values, stable row height, clear selection and useful empty states.
- Cards: content-led hierarchy; avoid decorative cards that duplicate headings or metadata.
- Panels: consistent header, actions, scroll behavior, resizing and close affordances.
- Dialogs: predictable width, clear title and action order, focus containment, Escape behavior when safe, and focus restoration.
- Window chrome: consistent title/action placement, visible active state, correct stacking and a clear distinction between shell controls and app controls.
- Notifications: concise language, severity label/icon and actionable recovery where possible.
- Empty/loading/error states: explain what is happening and provide the next valid action; never use decorative placeholder content as a substitute for real data.

## 6. Accessibility and input

Meet WCAG AA contrast for text and meaningful controls. Never rely on color alone for status or selection. Support keyboard-only navigation, visible focus, logical tab order, accessible names, scalable text, high-contrast preference and reduced motion. Touch targets should be comfortably usable; where a dense expert layout requires smaller visual controls, preserve a larger hit area.

## 7. Product-specific expression

Keep shared primitives consistent while allowing product-specific layouts and vocabulary. Developer tools may be denser than consumer workflows; a media workspace may prioritize the canvas or timeline; a security console may prioritize trustworthy status and clear recovery; a desktop shell may prioritize window management and app discovery. Do not force identical dashboards onto unrelated products.

Application-owned content, charts, waveforms, previews and domain-specific visualization retain their meaning and native color. Brand chrome must not distort measured data or user media.

## 8. Implementation rules

- Prefer existing token files and component systems; remove duplicate, contradictory or dead theme overrides only after verifying their consumers.
- Do not add CSS that silently assumes every screen has the same DOM structure. Use documented semantic component classes or native toolkit equivalents.
- Native, web and hybrid interfaces must share semantic token values even when their implementation adapters differ (CSS, QSS, Win32, Tk or other native toolkit).
- Keep theme switching, scale, density, high contrast and reduced motion consistent across all windows of the same application.
- Preserve existing behavior, data ownership, offline/local-only boundaries and product maturity. Visual polish must not imply that an unavailable backend or native capability exists.
- Do not use placeholder metrics, fabricated records or simulated status as if they were live system facts.

## 9. Completion gate

A product is visually complete only when:

- Every applicable surface in the inventory has an identified entry point and a documented owner.
- All surfaces use semantic tokens; no isolated legacy palette or unstyled secondary window remains.
- Light, dark, high-contrast and reduced-motion modes are checked where supported.
- Keyboard focus, validation, empty, loading, error and disabled states are checked.
- Layouts are reviewed at narrow, standard desktop, 16:9 and 4K sizes.
- No clipping, overlap, unreadable text, accidental horizontal scrolling or hidden primary action remains.
- The UI communicates only implemented capabilities and real data.
- Screenshots or equivalent visual evidence are captured for the home/workspace, catalog, settings, main work screen, representative dialog and representative secondary window.

A repository-wide token update is not proof that every application screen has passed this gate. Track implementation evidence per application and per surface.
