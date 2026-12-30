# IVHS Triad 22 — Shared Color System v1

**Status:** canonical cross-repository design token contract. **Palette size:** exactly 22 named colors.

The system is built around black, yellow and white. It is intended for product UI, desktop applications, documentation, charts, identity and release surfaces. It does not change application semantics, data, algorithms, measurements, waveform colors or safety meaning.

## The 22 canonical colors

| # | Name | HEX | Functional role |
|---:|---|---|---|
| 01 | Pitch Black | `#0A0A0A` | Strong ink and high-contrast contours |
| 02 | Carbon Signal | `#141414` | Base dark surface |
| 03 | Asphalt Core | `#1F1F1F` | Raised cards and panels |
| 04 | Graphite Slate | `#2E2E2E` | Active raised controls |
| 05 | Iron Fog | `#4A4A4A` | Strong borders and secondary text on light |
| 06 | Steel Ash | `#737373` | Muted labels and inactive icons |
| 07 | Solar Punch | `#FFE600` | Primary brand and CTA accent |
| 08 | Acid Volt | `#F7FF00` | Rare high-attention signal |
| 09 | Amber Hazard | `#FFC400` | Warning and active state |
| 10 | Warm Ochre | `#E09F00` | Hover and warm transition |
| 11 | Bronze Rust | `#A66A00` | Deep accent and light-theme emphasis |
| 12 | Lemon Mist | `#FFF9B0` | Soft selected/notice surface |
| 13 | Pure Chalk | `#FFFFFF` | Text on dark and clean light surface |
| 14 | Paper Snow | `#FAFAFA` | Light page base |
| 15 | Alabaster Card | `#F2F2F0` | Light card surface |
| 16 | Warm Stone | `#E5E3DC` | Warm divider |
| 17 | Silver Hairline | `#D4D4D4` | Light border and table grid |
| 18 | Obsidian Ink | `#050505` | Deepest ink / dark page |
| 19 | Mustard Gold | `#CCA000` | Secondary chart series |
| 20 | Sandstone Cream | `#F5EED6` | Warm light surface / secondary text on dark |
| 21 | Charcoal Haze | `#3B3B3A` | Warm dark neutral |
| 22 | Bright Ivory | `#FCFBF7` | Soft light page |

Machine-readable tokens: [ivhs-color-system-v1.json](ivhs-color-system-v1.json).

## Semantic themes

**Dark:** Obsidian Ink page, Carbon Signal surfaces, Asphalt Core raised cards, Pure Chalk text, Solar Punch action accent. Use Sandstone Cream for warmer secondary information. Borders use Iron Fog or Graphite Slate.

**Light:** Bright Ivory or Paper Snow page, Pure Chalk surfaces, Alabaster Card raised surfaces, Pitch Black text, Solar Punch action accent. Use Iron Fog for secondary text, Silver Hairline for subtle borders and Lemon Mist for selection surfaces.

Components consume semantic roles such as page, surface, text, muted, border, accent, accentHover, warning and selection rather than duplicating inline hex values.

## 60 / 30 / 10 composition

- **55–65%** light, clean surfaces where a light canvas suits the product; dark-first engineering tools invert the canvas while retaining the same hierarchy.
- **20–30%** black/graphite structure.
- **5–15%** yellow accents. Keep Solar Punch and Acid Volt scarce; prefer them for focused actions, selected state and key metrics.

The ratio describes visual area, not pixel-perfect quotas. Dense editors, terminal output, waveform canvases, scientific evidence and imported media retain purpose-built surfaces.

## Contrast and accessibility contract

- Text on yellow surfaces is Pitch Black / Obsidian Ink, never white.
- Yellow is not used for long body text on white or ivory.
- Warm Ochre and Mustard Gold are graphic/hover colors, not small text on light backgrounds.
- Steel Ash is used for muted text only after contrast checking against its actual surface; choose Iron Fog when in doubt.
- Every status also has a text label, icon, shape or pattern. Color is never the only carrier of status.
- Focus indicators remain visible in both themes; keyboard focus is not represented by hover alone.
- Reduced-motion and high-contrast preferences remain effective.

## Product-specific constraints

- Scientific charts, hardware measurements, audio waveforms, spectral plots, syntax highlighting and user-authored content preserve domain meaning. Apply the palette to their chrome and annotation layers, not by blindly recoloring data.
- Do not invent additional brand colors. Retain a non-brand safety/status color only where an established protocol or accessibility requirement needs it; document that exception.
- Preserve public APIs, file formats, command IDs, accessibility behavior and platform conventions while applying the theme.

## Integration checklist

1. Use the JSON semantic map as the source of token names and values.
2. Map native widget states to semantic tokens, not duplicated inline hex values.
3. Verify normal, hover, pressed, selected, disabled, focus, error and warning states.
4. Test dark and light surfaces at actual text size and verify contrast.
5. Keep data visualizations and measured values semantically honest.
6. Run existing tests and native desktop smoke checks after theme changes.
