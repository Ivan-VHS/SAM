# IVHS Product Design System

**One shared visual grammar. Distinct product identities.**

This directory contains the versioned, project-local snapshot of the Ivan-VHS design contracts. Shared rules make the portfolio feel coherent; they do not turn every product into the same application.

## Canonical contracts

- [IVHS Triad 22 — shared color system](IVHS_COLOR_SYSTEM_V1.md) and [machine-readable palette](ivhs-color-system-v1.json): black, white and signal yellow form the common visual foundation. Use semantic roles rather than one-off hex values.
- [Native application tokens](native-application-2026.tokens.json): spacing, surfaces, radii, motion, typography fallbacks, icon geometry, accessibility and rendering guidance.
- [Unified typography — UTS-30](TYPOGRAPHY_SYSTEM_V1.md), [font register](typography-v1.json), [CSS](typography-v1.css) and [Qt stylesheet](typography-v1.qss): one controlled type vocabulary for interface, editorial and code surfaces.
- [Future Luminous Functionalism](FUTURE_LUMINOUS_FUNCTIONALISM_V1.md) and [material layer](future-luminous-functionalism-v1.css): depth and tactile treatment without decorative noise.
- [Responsive layout contract](ui-resolution-layout-v2.json) and [CSS primitives](ui-resolution-layout-v2.css): fluid layouts and deliberate behavior across screen sizes.

## Shared interaction rules

1. Build on the 8 px layout grid and the documented 4/8/12/16/24/32/40/48 px spacing scale. Use the shared 20/16/10 px window, card and control radii unless a platform-native control requires otherwise.
2. Prefer semantic surface, text, border, accent, selection and focus tokens. Do not scatter literal colors through components.
3. Keep the common black/white/yellow foundation recognizable, while preserving documented product accents and domain colors. Never recolor waveforms, scientific plots, measurements, syntax classes or user-authored media just to make them match the shell.
4. A status must have text and/or a glyph in addition to color. Maintain at least 4.5:1 body-text contrast, visible keyboard focus, reduced-motion support and accessible names.
5. Keep touch targets at least 44 px where touch input is expected. Do not create density by clipping actions or shrinking text.
6. Limit a viewport to three elevation levels. Use translucency only for navigation, floating toolbars and non-content overlays; keep code, logs, tables, forms, waveforms and scientific plots opaque and legible.
7. Motion must communicate state or spatial change, remain interruptible and respect reduced-motion settings. Avoid decorative animation loops.
8. Treat this directory as a design contract, not proof that every listed component or visual treatment is already implemented.

## Product-specific expression

The shared system is a foundation, not a brand replacement:

- **Pytyliki:** diagnostics, hardware evidence and operator workbench.
- **Reaper:** language tooling, compiler surfaces and Reaper Studio.
- **OPlague:** device inventory, driver evidence and controlled lifecycle operations; retain its scoped product identity.
- **VentuSample:** audio workstation and deterministic sample generation; preserve audio-domain colors and its product theme.
- **Duck:** operating-system foundation with the Mora desktop shell; keep host-side and kernel capabilities clearly distinguished. The DAK repository name and legacy machine identifiers are separate from the product name.
- **Kaskad:** mathematical research, proof records and the K3 positional system.
- **SAM:** merge orchestration and audit queues; keep terminal and log surfaces text-first.
- **Kungen:** Shotokan learning and editorial training records; preserve the KUNGEN visual identity.

## Validation

Run the canonical palette and contrast check before changing shared colors:

    python3 design-system/validate_palette.py

The design-review workflow runs this check for pull requests. Update the palette JSON, its validator and the documented semantic contract together; do not silently fork shared tokens.
