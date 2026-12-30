# Maximalist Art Direction Standard

**Standard ID:** IVHS-ART-001  
**Version:** 1.0.0  
**Status:** Normative / mandatory for every user-facing visual surface  
**Scope:** All Ivan-VHS repositories, products, interfaces, illustrations, artwork, documentation visuals, promotional material and generated assets

## 1. Authority

Maximalism is the default visual direction across the portfolio. This standard supersedes any conflicting instruction that prescribes minimalist visual styling, empty abstraction, flat placeholder art, skeletal illustration or reduction of expressive content to bare geometry. Existing product identity, domain palettes, platform conventions and functional layouts remain valid; their visual execution must follow this standard.

This is a visual and artistic rule. It does not authorize unnecessary architectural complexity, larger binaries, ornamental runtime dependencies, false telemetry, inaccessible interfaces or changes to public APIs, ABIs, file formats and deterministic behavior.

## 2. Core doctrine

Every visual surface must communicate the full meaning of its subject with confident composition, dimensional form, material character, rich detail and intentional visual abundance. A design should feel authored, current, distinctive and complete—not like a wireframe, placeholder, icon sheet or stripped-down mockup.

**Maximalism is meaningful richness, not random clutter.** Maintain a clear focal point, readable information hierarchy, strong contrast, predictable interaction and purposeful grouping. Use breathing room to support the composition, never as a substitute for visual content or as the defining minimalist aesthetic.

## 3. Prohibited visual shortcuts

Do not use the following as the final treatment of a user-facing surface:

- Stick figures, generic geometric people, circle-and-line characters, flat mannequin silhouettes or simplified vector humans in place of fully realized people.
- A flat plane, empty gradient or blank geometric field in place of a scene with perspective, spatial depth, lighting and material presence.
- Empty abstract shapes, generic blobs, arbitrary geometry or decorative lines that carry no subject-specific meaning.
- Oversimplified line art, wireframe-only drawings, thin outlines or placeholder glyphs as substitutes for a complete illustration, character, object or environment.
- Monochrome wireframes, empty cards, skeletal hero sections, bare shapes and untextured surfaces when the task calls for finished art direction.
- Minimalist visual styling as a default brand, application, illustration, marketing or documentation direction.

Vector and SVG technologies remain valid implementation formats for diagrams, logos, crisp functional symbols and richly developed illustration. They must not be used to reduce human subjects, spatial scenes or expressive artwork to primitive geometry.

Small functional glyphs may remain concise where size and interaction demand it. They must never be presented as finished character art or as a replacement for a meaningful illustration.

## 4. Full artistic execution

When a visual contains people or characters, provide believable anatomy and proportion, expressive faces, complete hands and feet where visible, coherent poses, convincing movement, articulated clothing and distinct material rendering. Show the whole figure when the scene or action requires it. Do not crop away important anatomy or use a generic silhouette to avoid rendering the subject.

When a visual contains a scene, establish foreground, middle ground and background; clear camera perspective; believable scale; coherent light direction; contact shadows; atmospheric depth; and a composition that explains the subject's context.

When a visual contains objects or interfaces, distinguish their materials through highlights, reflections, roughness, texture, edge treatment, cast shadows and layered construction. Use glass, metal, paper, fabric, stone, wood, enamel, plastic or other materials only where they support the product's visual identity and meaning.

Illustration, photography, 3D rendering, painterly work, editorial collage, detailed vector craft and mixed media are all acceptable when they deliver complete, high-quality results. Choose the medium for the subject; do not force every project into one generic style.

## 5. Maximalist interface direction

User interfaces must use expressive, layered composition rather than minimalist emptiness:

- Give the application a recognizable art direction through typography, color, material, lighting, texture, iconography and product-specific visual motifs.
- Build meaningful depth with foreground/background separation, layered surfaces, raised work areas, shadows, tonal transitions, frames and carefully controlled translucency.
- Use expressive display typography for major anchors and a well-defined text hierarchy for navigation, task content, metadata and diagnostics.
- Use purposeful ornament, borders, accents, badges, labels, surface patterns and illustrated details when they reinforce product identity or explain structure.
- Make cards, panels, menus, empty states, onboarding, settings and status surfaces feel like parts of one designed world—not interchangeable blank rectangles.
- Prefer detailed, context-specific pictograms and rich artwork for feature-level visuals. Functional glyphs must remain crisp, legible and consistent.
- Use color with intent. Product-specific palettes remain authoritative; richer tonal ranges and secondary accents may support depth without corrupting status semantics.
- Show real content and meaningful examples in empty states, onboarding and documentation visuals. Do not use decorative fake data or controls.

Whitespace, restrained components and simple layouts are allowed when they improve task execution, readability or accessibility. They are not allowed to become the default artistic identity or an excuse for unfinished visual work.

## 6. Domain-specific application

- **Operating systems and desktop shells:** expressive window chrome, rich but coherent workspace surfaces, dimensional application identity, carefully composed system states and fully developed artwork where characters or environments are shown.
- **Developer and systems tools:** a precise workbench with layered editors, rich navigation, detailed diagnostics, meaningful data visualization and domain-specific iconography. Do not add decorative controls or sacrifice code/data density.
- **Creative and audio tools:** detailed waveforms, spectrograms, timelines, instruments, effect chains, material controls and distinctive creative surfaces. Audio modules remain in their owning products only.
- **Games and character-driven products:** production-quality full-figure character art, complete pose and motion coverage, dimensional arenas, layered environments, coherent lighting and expressive effects. Gameplay coordinates, hitboxes and deterministic simulation remain independent from artwork.
- **Video and image tools:** cinematic image hierarchy, carefully art-directed player chrome, media-aware surfaces, meaningful scopes and authentic image treatment. Never invent telemetry or pretend decorative imagery is measured data.
- **Build, automation and utility products:** rich but task-appropriate dashboards, pipeline views, state visualization and contextual surfaces. Keep every control functional and every state truthful.
- **Documentation and repository presentation:** replace skeletal diagrams and empty banners with meaningful visual explanations, finished diagrams, detailed screenshots and deliberate editorial composition.

A headless library, CLI or low-level kernel component does not need an artificial graphical interface. Apply maximalist art direction to the visual surfaces that actually exist: documentation, diagrams, reports, help systems, tools and user-facing output.

## 7. Asset and content integrity

- Use assets with clear ownership, provenance and licensing.
- Do not fabricate screenshots, product states, device capabilities, runtime output or visual evidence.
- Do not use stock placeholders when approved product artwork or representative real output is required.
- Keep source artwork, atlases, manifests, crop rules, localization and responsive variants synchronized.
- Preserve product-specific character identity, palettes and design history; do not homogenize distinct products into one generic illustration style.

## 8. Accessibility, performance and interaction

Art direction must remain usable. Preserve WCAG 2.2 AA as the baseline for web surfaces and the equivalent platform accessibility requirements for native applications. Maintain text contrast, keyboard operation, focus visibility, scalable text, clear states and adequate hit targets.

Textures, shadows, gradients, image layers and motion must not obscure text or status. Respect reduced-motion settings. Keep animation interruptible and avoid expensive effects on low-power or unsupported hardware. Prefer authored assets and bounded effects over runtime decoration that harms startup, memory, CPU or GPU budgets.

Visual richness never justifies inert controls, fake progress, fabricated telemetry, misleading status color or success feedback before an operation succeeds.

## 9. Implementation and review requirements

1. Inspect the existing UI, art pipeline, assets, product conventions and runtime before changing visuals.
2. Update the source of truth and all generated or derived adapters; do not edit generated output alone.
3. Replace minimalist or schematic treatments in the affected visual surface rather than merely adding this document.
4. Keep functionality, platform behavior, APIs, ABIs, serialization, accessibility and deterministic behavior intact.
5. Capture before/after evidence at supported display sizes and relevant application states.
6. Run visual regression, asset validation, UI tests and the narrowest relevant build checks.
7. Report adoption honestly: **documented**, **assets upgraded**, **runtime integrated**, or **visually verified**. A policy file alone is not proof of an implemented redesign.

## 10. Acceptance checklist

- [ ] Maximalist art direction is the default; no conflicting minimalist visual rule remains in the active design standard.
- [ ] People and characters are fully realized rather than represented by primitive vector figures or flat silhouettes.
- [ ] Scenes and objects communicate perspective, volume, light, material and meaningful context.
- [ ] Illustrations, icons, empty states and documentation visuals are subject-specific and finished.
- [ ] UI composition has purposeful layers, typography, color, depth and material richness.
- [ ] Visual abundance supports meaning and does not become random clutter.
- [ ] Accessibility, responsive behavior, performance and real interaction states remain intact.
- [ ] Runtime screenshots and automated checks support any claim of visual completion.

**Normative rule:** a visual surface that is only documented but still renders the rejected minimalist or schematic treatment is not conformant.
