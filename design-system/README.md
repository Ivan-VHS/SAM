# IVHS Design System — Portfolio Index

**Status:** shared design-system entrypoint and adoption contract, 2026.  
**Scope:** visual identity, UI composition, typography, interaction and accessibility across the Ivan-VHS product portfolio.

The goal is one coherent product family: recognizable structure and quality across applications, without flattening their different jobs into one generic interface.

## Shared visual language

- **Portfolio reference:** IVHS Triad 22 (Noir / Chalk / Signal Yellow) defines the shared palette vocabulary. Duck / Mora uses the strict black, white and yellow treatment. Other products keep their explicitly registered product themes; common components map semantic roles through local adapters instead of forcing a global recolor.
- **Material language:** Future Luminous Functionalism — calm chassis, raised work surfaces, tactile controls, recessed data wells and useful information layers.
- **Typography:** use the shared UTS-30 catalogue and semantic font roles. Prefer Inter for interface text and JetBrains Mono / IBM Plex Mono for code, identifiers and measurements. Display and script faces are accents, never substitutes for dense UI text.
- **Geometry:** consume the local layout and native token adapters where available. Reuse spacing, radii, elevation and focus tokens instead of inventing per-screen values.
- **Domain integrity:** preserve meaningful product accents, diagnostics, waveform/spectral colors, measurements, code syntax, severity and source evidence. Common chrome may unify; real data must not be cosmetically recolored.

## Composition rules

1. Limit a viewport to **three visible elevation levels**: foundation, work surface and overlay/control layer.
2. Keep one clear primary action per work area; group secondary actions by context.
3. Use the product's registered accent sparingly. For products on the IVHS Triad, reserve Solar Punch for primary actions, selected states and key emphasis; never use yellow as long-form body text on white.
4. Build depth from restrained borders, contact shadows and subtle achromatic highlights. Avoid heavy blur, neon glow, decorative screws and fake hardware.
5. Use grids and spacing from the local layout tokens. At 16:9 / 4K and narrow window sizes, reflow content rather than clip actions or shrink text.
6. Give every interactive control clear default, hover, pressed, selected, disabled and keyboard-focus states.
7. Keep charts, timelines, waveforms, diagnostics and meters truthful: preserve labels, units, thresholds, color semantics and provenance.

## Shared component grammar

Applications should use the same interaction grammar where the platform allows it:

- **Application shell:** stable title area, primary navigation and contextual actions.
- **Workspace:** one dominant work surface with a predictable content hierarchy.
- **Inspector:** secondary properties and metadata, separate from the primary task.
- **Collections:** consistent search, filtering, sorting, empty states and selection behavior.
- **Status:** concise label plus icon/shape where needed; never color alone.
- **Feedback:** consistent loading, success, warning, error and destructive-confirmation patterns.
- **Command surface:** predictable keyboard access and discoverable shortcuts where a command palette exists.

These are shared patterns, not a mandate to make every product use the same screen layout.

## Accessibility and performance

- Preserve keyboard operation, logical focus order, accessible names and visible focus in both themes.
- Respect reduced-motion and high-contrast settings. Motion should confirm a state change, not decorate idle UI.
- For touch-operated surfaces, aim for at least 44 CSS px interactive targets.
- Check contrast at actual text size and surface combination; pair status colors with text or shape.
- Avoid expensive always-on blur, animated backgrounds and unnecessary polling. Visual polish must not increase idle CPU/GPU load or delay tool launch.
- Keep data, code, safety and system boundaries more prominent than ornamental styling.

## Product-specific direction

The shared system supplies the frame and interaction grammar. Each application keeps the motif that explains its work:

| Product | Role | Visual motif |
|---|---|---|
| Reaper | Language, compiler and Studio IDE | Strata Form · Nous Forge · Chronos Weave |
| Pytyliki | Diagnostics and system utilities | Soma Diagnostics · Terra Ledger · Strata Form |
| VentuSample | Audio workstation and sample generator | Prism Synth · Aether Flow · Chronos Weave |
| OPlague | Security and inspection | Soma Diagnostics · Strata Form · Nous Forge |
| Duck / Mora | Operating system and desktop shell | Strata Form · Aura Interface · Aether Flow |
| SAM | Automation and coordination | Lumen Collab · Chronos Weave · Terra Ledger |
| Kaskad | Research, evidence and knowledge | Terra Ledger · Nous Forge · Lumen Collab |
| Kungen | Editorial knowledge and training | Veil Archive · Terra Ledger · Aura Interface |

## Authority and implementation order

1. **Color:** the product's registered palette is authoritative; IVHS Triad 22 provides shared role names and reference colors where adopted. Use semantic token files, not copied hex values.
2. **Material / composition:** `FUTURE_LUMINOUS_FUNCTIONALISM_V1.md`.
3. **Typography:** `TYPOGRAPHY_SYSTEM_V1.md` and its JSON/CSS/QSS/native adapters where present. The shared source of truth is [UTS-30 in Reaper](https://github.com/Ivan-VHS/Reaper/blob/main/design-system/TYPOGRAPHY_SYSTEM_V1.md).
4. **Layout / native surfaces:** the local `ui-resolution-layout-v2` and `native-application-2026.tokens.json` adapters where present.
5. **Product theme:** local named theme adapter. A product theme may specialize the frame, but may not silently redefine shared semantic roles.

If an adapter is missing, reference the shared contract and add a local adapter before migrating production screens. Do not invent a parallel token catalog.

## Adoption checklist

- [ ] Reuse semantic tokens from the active product palette; no new hard-coded palette values in shared chrome.
- [ ] Align typography roles and remove one-off font choices.
- [ ] Apply shared shell, workspace, inspector and status patterns.
- [ ] Preserve each product's registered identity and domain-data colors.
- [ ] Verify keyboard, focus, reduced motion, contrast and touch targets.
- [ ] Compare screenshots at 16:9 / 4K and narrow-window layouts.
- [ ] Run the repository's existing build, tests and visual/smoke checks.

**Important:** this index defines the common direction and review contract. It does not claim that every legacy screen has already been migrated. A screen is considered adopted only after implementation and verification.

## Local product profile

**Product role:** Portfolio automation and coordination surfaces.  
**Recommended motifs:** Lumen Collab + Chronos Weave + Terra Ledger.  
**Accent / domain boundary:** Use the shared monochrome/yellow frame for orchestration views. Keep terminal output text-first and make queue, audit and dependency states explicit rather than relying on decorative color.

## Available local adapters

- [FUTURE_LUMINOUS_FUNCTIONALISM_V1.md](FUTURE_LUMINOUS_FUNCTIONALISM_V1.md)
- [TYPOGRAPHY_SYSTEM_V1.md](TYPOGRAPHY_SYSTEM_V1.md)
- [ivhs-color-system-v1.css](ivhs-color-system-v1.css)
- [ivhs-color-system-v1.qss](ivhs-color-system-v1.qss)
- [native-application-2026.tokens.json](native-application-2026.tokens.json)
- [typography-v1.json](typography-v1.json)
- [typography-v1.css](typography-v1.css)
- [typography-v1.qss](typography-v1.qss)
- [typography-v1.h](typography-v1.h)
- [ui-resolution-layout-v2.json](ui-resolution-layout-v2.json)
- [ui-resolution-layout-v2.css](ui-resolution-layout-v2.css)
- [concept-visual-profile.v1.json](concept-visual-profile.v1.json)
- [concept-visual-system.v1.css](concept-visual-system.v1.css)

## Ivan-VHS portfolio binding

This repository's product-specific authoring and interface profile is recorded in [ivan-vhs-project-profile.v1.json](ivan-vhs-project-profile.v1.json). It binds the shared Ivan-VHS visual and engineering grammar to this product's own runtime stack, domain vocabulary, accessibility rules and maturity boundaries.

The registered product palette remains authoritative. When present, [product-palette.v2.json](product-palette.v2.json) is the source of product surface and accent values. Shared signal yellow is a semantic cue, not a replacement accent. Do not recolor diagnostics, proofs, telemetry, waveforms or source media.

This file is an integration contract, not evidence that every legacy screen has been migrated. Production adoption requires a native adapter, owning-module tests and host verification.
