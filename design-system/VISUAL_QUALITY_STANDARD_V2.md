# Visual Quality Standard v2

## Purpose
Every public-facing screen, product preview, README visual, diagram and illustration must look intentionally art-directed rather than assembled from placeholders. This standard governs the presentation layer across the repository.

## Visual direction
- Use a disciplined near-black / white / signal-yellow foundation for shared product chrome. Keep a product-specific secondary accent only when its role is documented and restrained.
- Establish hierarchy through composition, scale, spacing and contrast before adding decoration.
- Prefer matte, layered surfaces, fine borders, confident typography and precise alignment over excessive blur, gradients, glow or rounded-card repetition.
- Use one coherent icon family per interface. Icons must have consistent optical weight, alignment, geometry and active-state behavior.
- Keep labels, controls and metadata readable at real device sizes; never rely on color alone to communicate state.

## Illustration and image quality
Stick figures, head-and-line bodies, primitive geometric people, generic clip-art, emoji used as production iconography, rough placeholder silhouettes, low-resolution screenshots, distorted aspect ratios and stretched images are not acceptable as final assets.

Human subjects must use believable anatomy and joint articulation, deliberate balance, natural weight distribution, clean silhouettes and coherent lighting. Clothing, equipment and material details must be appropriate to the subject. When a movement or technique is being taught, the illustration must remain biomechanically accurate; artistic polish must never change the underlying instruction.

Technical diagrams must have a clear reading order, meaningful line-weight hierarchy, consistent arrowheads, legible labels, correct proportions and enough negative space to distinguish primary information from annotations. Decorative imagery must not compete with the task.

## Asset requirements
- Prefer scalable SVG for diagrams, marks and interface iconography; use high-resolution raster artwork for painterly or photographic subjects.
- Preserve the source aspect ratio. Use `contain` for instructional diagrams and full-body illustrations; crop only editorial covers and photography where the crop is intentional.
- Keep source artwork separate from labels and interface controls so translations and responsive layouts remain possible.
- Give every informative image useful alternative text. Decorative images must be hidden from assistive technology.
- Do not reuse an image simply because it exists. Confirm that it matches the current product, feature, subject and visual direction.

## Interface finish
- Give every screen a clear primary action and a visible information hierarchy.
- Use consistent spacing, type scale, button geometry, focus states, table density and responsive behavior.
- Design empty, loading, error, disabled, hover and keyboard-focus states as carefully as the default state.
- Keep motion restrained and respect `prefers-reduced-motion`.
- Remove duplicate visual treatments and stale legacy styles when a replacement is verified.

## Acceptance checklist
1. No placeholder or primitive artwork remains in the updated surface.
2. Typography, spacing, contrast and component geometry are coherent with the shared system.
3. Images retain correct proportions and are sharp at their rendered size.
4. The layout works at narrow and wide viewports.
5. Keyboard focus and reduced-motion behavior remain usable.
6. No application behavior, data flow or accessibility semantics were broken by presentation changes.
