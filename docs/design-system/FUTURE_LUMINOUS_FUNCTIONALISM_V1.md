# Future Luminous Functionalism UI — portfolio standard v1

> **Current precedence:** [IVHS NEXTGEN 2027](IVHS_NEXTGEN_2027.md) governs portfolio brand palette, components and product chrome. Earlier product-local brand-palette exceptions in this v1 reference are retained only as migration history; new and refreshed chrome uses IVHS Triad 22. Semantic status colors and domain-data colors remain unchanged.

**Status:** portfolio-wide visual reference adopted for application and workstation interfaces.  
**Source:** user-provided ten-concept reference, “Future Luminous Functionalism UI”.

## Non-negotiable palette rule

This standard changes **material, depth, lighting, shape, texture and composition only**. It does not replace, normalize, recolor or merge product palettes.

- Keep each product's existing light/dark themes and every semantic token value unchanged.
- Keep brand, warning, error, success, selection, waveform, diagnostic and measurement colors exactly as defined by that product.
- Use only achromatic translucent highlights and shadows for lighting: white/black at low alpha. Do not introduce a new accent hue.
- Product-owned material systems (including VentuSample Lobster Noir, Pytyliki Warm Atelier, Duck/Mora and KUNGEN) remain authoritative.

## Visual construction

Treat the interface as a set of useful, tactile layers rather than a flat sheet with random shadows.

1. **Chassis / foundation:** calm, stable application canvas; restrained edge definition.
2. **Work surfaces:** raised plates for functional groups, with a subtle top bevel and contact shadow.
3. **Controls:** raised caps for actions; recessed wells for inputs, numeric readouts and meters. The visual state must track the real control state.
4. **Information layers:** translucent or paper-like overlays only where they clarify hierarchy; text and controls must remain fully legible.
5. **Signal / data layer:** organic contours, wave ribbons, node links and tiny glints may visualize real data or relationships. Do not use them as meaningless decoration.

Use no more than three visible elevation levels in one viewport. Keep radii and bevels consistent within a product. Avoid heavy blur, oversized shadows, faux screws and decorative hardware that imply functionality the product does not have.

## Ten reference motifs and their functional meaning

| Motif | Apply it to |
|---|---|
| **Aether Flow** | Live signal paths, audio routing, event streams and relationships between system components. |
| **Prism Synth** | Parameter workstations, knobs, sliders, meters, envelopes and sound-shaping controls. |
| **Veil Archive** | Presets, documents, history, saved states, records and local-first archives. |
| **Strata Form** | Desktop shells, window layers, settings panels, navigation and grouped system controls. |
| **Chronos Weave** | Timelines, sequencers, task queues, automation and version history. |
| **Soma Diagnostics** | System health, device diagnostics, profiling, performance and evidence panels. |
| **Lumen Collab** | Shared workspaces, dependency graphs, team state and connected project views. |
| **Terra Ledger** | Tables, inventories, repository status, budgets, measurements and comparable records. |
| **Nous Forge** | Knowledge maps, module graphs, research structures and composable workflows. |
| **Aura Interface** | Launchers, app grids, command surfaces, settings tiles and entry points. |

A product may combine several motifs. Select the motif because it explains the task, not because the illustration looks attractive.

## Portfolio mapping

- **VentuSample:** Prism Synth + Aether Flow + Chronos Weave. Keep the existing Lobster Noir physical-material implementation; extend it with organic signal-flow and layered session views without changing Lobster Pink or any audio-data colors.
- **Reaper:** Prism Synth + Strata Form + Chronos Weave + Veil Archive. Make editor, processor, timeline and preset hierarchy tactile while retaining all selectable Reaper themes.
- **Pytyliki:** Soma Diagnostics + Terra Ledger + Strata Form. Emphasize diagnostic evidence, hardware profiles and dense readings; preserve Warm Atelier and all telemetry meanings.
- **OPlague:** Soma Diagnostics + Strata Form + Nous Forge. Make read-only inspection, device topology and evidence panels spatially clear; retain the product's current palette and read-only boundary.
- **Duck / DAK:** Strata Form + Aura Interface + Aether Flow. Use layered desktop surfaces, clear window depth and tactile launcher tiles; preserve the active Mora/DAK theme and semantic system colors.
- **Kaskad:** Terra Ledger + Nous Forge + Lumen Collab. Use clean mathematical tables, connected proof/research structures and layered evidence surfaces; keep Kaskad's palette.
- **Ynifed:** Veil Archive + Chronos Weave + Terra Ledger. Treat decision records, revisions and timelines as layered documents; keep Ynifed's own color identity.
- **MEMENTO:** Veil Archive + Lumen Collab + Aether Flow. Give notes, context links and workspace states distinct physical layers; preserve local-first and status semantics.
- **SAM:** Lumen Collab + Chronos Weave + Terra Ledger. Use tactile queue stages, audit records and connected dependency views. Keep the terminal/CLI surface text-first rather than simulating a GUI.
- **KUNGEN:** Veil Archive + Terra Ledger + Aura Interface. Use editorial paper layers, readable technique catalogues and structured training records; preserve the KUNGEN violet/lilac identity and the distinction between sourced facts and personal practice notes.

## Interaction and accessibility contract

- Preserve existing control behavior, keyboard operation, focus order, shortcuts, persistence, and accessibility names.
- Focus is a separate, visible state; never represent focus by hover or color alone.
- Target at least 44 CSS px for touch controls where the platform is touch-operated; do not shrink desktop controls to create visual density.
- Respect reduced-motion preferences. Motion should confirm state and direction, not decorate every surface.
- Preserve contrast and do not place text over texture, glass glare or busy contours.
- At 16:9 and 4K, use scalable spacing and responsive grids; never solve fit by clipping actions or shrinking text below readable sizes.
- Keep data visualizations truthful: preserve units, labels, thresholds and source-specific colors.

## Review gate

A visual change is accepted only when:
- the palette diff is empty (unless a separate, explicitly approved palette change exists);
- every material effect is non-blocking and does not intercept input;
- controls still expose their real states and work by mouse, keyboard and touch where supported;
- reduced-motion and focus-visible states remain correct;
- 16:9 / 4K and narrow-window layouts remain usable;
- screenshots and interaction checks show hierarchy improved without loss of information.

This is a design contract, not evidence that every native screen has already been migrated. Native toolkits must implement the same material roles using their own supported drawing primitives.
