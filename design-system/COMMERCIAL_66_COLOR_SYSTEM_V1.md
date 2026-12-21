# COMMERCIAL 66 — shared color system v1

**Status:** shared portfolio palette and semantic design contract. **Palette:** exactly 66 named colors.

The system unifies repository graphics and application chrome around restrained neutral surfaces, a warm yellow action color and controlled project-specific accents. It is designed for desktop UI, websites, dashboards, documentation, diagrams and release artwork.

## The 66 colors

| # | Name | HEX | Family |
|---:|---|---|---|
| 01 | Porcelain | `#F8F7F2` | neutral |
| 02 | Warm Mist | `#F0EEE7` | neutral |
| 03 | Soft Sand | `#E4E0D6` | neutral |
| 04 | Stone | `#D3CEC2` | neutral |
| 05 | Taupe | `#B8B2A5` | neutral |
| 06 | Warm Gray | `#8F897E` | neutral |
| 07 | Graphite Gray | `#66645D` | neutral |
| 08 | Charcoal | `#3F4140` | neutral |
| 09 | Ink | `#252827` | neutral |
| 10 | Night | `#151918` | neutral |
| 11 | Pure White | `#FFFFFF` | neutral |
| 12 | Deep Black | `#0B0D0C` | neutral |
| 13 | Vanilla | `#FFF4C2` | gold |
| 14 | Soft Lemon | `#FFE58A` | gold |
| 15 | Golden Light | `#FFD34E` | gold |
| 16 | Signal Yellow | `#FFC928` | gold |
| 17 | Rich Gold | `#F4B900` | gold |
| 18 | Amber Gold | `#DDA000` | gold |
| 19 | Antique Gold | `#B88200` | gold |
| 20 | Deep Ochre | `#8F6500` | gold |
| 21 | Dark Gold | `#5F4700` | gold |
| 22 | Cream Peach | `#FFF0E3` | orange |
| 23 | Soft Apricot | `#FFD9B8` | orange |
| 24 | Peach | `#FFBE8A` | orange |
| 25 | Tangerine Light | `#FFA15C` | orange |
| 26 | Warm Orange | `#F4863D` | orange |
| 27 | Action Orange | `#E96B2C` | orange |
| 28 | Burnt Orange | `#C6531F` | orange |
| 29 | Copper | `#963D1B` | orange |
| 30 | Dark Copper | `#622B19` | orange |
| 31 | Rose Cream | `#FFE9E5` | red |
| 32 | Blush | `#FFC9C0` | red |
| 33 | Soft Coral | `#FFA79B` | red |
| 34 | Coral | `#F78375` | red |
| 35 | Living Red | `#E9635B` | red |
| 36 | Crimson Coral | `#D84A45` | red |
| 37 | Rich Red | `#B83236` | red |
| 38 | Deep Crimson | `#8F252F` | red |
| 39 | Burgundy | `#5A1C28` | red |
| 40 | Mint White | `#EAF3E9` | green |
| 41 | Pale Sage | `#CDE4CC` | green |
| 42 | Soft Green | `#A9D2A9` | green |
| 43 | Fresh Green | `#7FB987` | green |
| 44 | Natural Green | `#5E9C6A` | green |
| 45 | Growth Green | `#438253` | green |
| 46 | Forest | `#2F6843` | green |
| 47 | Deep Forest | `#214D35` | green |
| 48 | Dark Emerald | `#153629` | green |
| 49 | Ice Blue | `#E8F1FA` | blue |
| 50 | Cloud Blue | `#C9DDF1` | blue |
| 51 | Soft Sky | `#A7C8E6` | blue |
| 52 | Clear Blue | `#7EACD5` | blue |
| 53 | Ocean Blue | `#588FC1` | blue |
| 54 | Trust Blue | `#3975A8` | blue |
| 55 | Royal Blue | `#285B87` | blue |
| 56 | Deep Navy | `#1B4165` | blue |
| 57 | Midnight Blue | `#122B45` | blue |
| 58 | Lilac White | `#F0ECF9` | violet |
| 59 | Mist Lavender | `#DCD3F0` | violet |
| 60 | Soft Lilac | `#C5B5E6` | violet |
| 61 | Lavender | `#A993D7` | violet |
| 62 | Orchid | `#8E73C4` | violet |
| 63 | Royal Violet | `#7359A8` | violet |
| 64 | Deep Violet | `#594387` | violet |
| 65 | Dark Plum | `#40315F` | violet |
| 66 | Midnight Purple | `#2A2140` | violet |

Machine-readable source: [commercial-66.json](commercial-66.json). CSS and Qt Widgets adapters remain available as [ivhs-color-system-v1.css](ivhs-color-system-v1.css) and [ivhs-color-system-v1.qss](ivhs-color-system-v1.qss) for backwards-compatible paths.

## Composition contract

- **60% neutral surfaces:** page, cards, canvas, calm whitespace and reading surfaces.
- **25% structural contrast:** ink, graphite, borders, panels and typography hierarchy.
- **10% primary accent:** the dominant brand/action color; use yellow for shared actions and the project identity accent for selected identity artwork.
- **5% secondary/status accents:** supporting family colors, charts and labeled states.

These are approximate visible-area targets. Dark-first interfaces invert the light/dark neutrals without changing the ratio. Do not force every palette hue into each screen.

## Product identity

This repository uses **Trust Blue** (`#3975A8`) as its restrained identity accent. Keep the shared yellow action token consistent, and use the identity accent for selected hero details, links or visualization highlights. It must not override semantic status or domain data colors.

## Accessibility and domain fidelity

Use dark ink on yellow surfaces. Avoid yellow for small body text. Verify text contrast at actual font sizes; target WCAG AA (4.5:1 for normal text and 3:1 for large text and meaningful UI boundaries). Every status also needs a text label, icon or shape. Preserve the meaning of measurements, safety results, audio waveforms, plots, source-code syntax and imported/user-authored images.

## Integration

Consume semantic roles from the CSS/QSS adapters rather than scattering literal hex values. Keep the 66 raw swatches available for illustration and chart design, but use semantic tokens for controls, states, text and surfaces.
