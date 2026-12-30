# IVHS Modern Product Experience 2027

> Shared product-design contract for the Ivan-VHS portfolio. Each repository keeps its own product identity while sharing the same interaction grammar, accessibility floor, documentation discipline and implementation quality.

**Status:** normative design direction and acceptance contract. This document does not claim that every listed visual rule is already implemented in shipped interfaces.

## 1. Art direction: quiet industrial editorial

The target is modern, confident and deliberately edited: a blend of editorial typography, precision-instrument clarity and restrained industrial surfaces.

- **Strong hierarchy, low noise.** One clear page title, one primary action, grouped supporting actions, and generous separation between unrelated tasks.
- **Useful contrast.** Neutral foundations, crisp borders, controlled emphasis and a single dominant action per context.
- **Real product texture.** Tables, timelines, code, diagrams and evidence are treated as first-class content, not decorated cards.
- **Motion with a job.** Transitions clarify state changes; they do not delay work or compete with the task.
- **Brand individuality.** Shared geometry and behavior are mandatory; product-specific identity remains owned by each product profile below.

Avoid novelty for novelty's sake: no ambient neon, gratuitous gradients, oversized pill controls, glass on every surface, decorative gauges, fake data, or animation that slows down frequent tasks.

## 2. Shared visual foundations

### Color roles

Use semantic roles, not one-off hex values scattered through the UI.

| Token | Shared default | Purpose |
|---|---|---|
| `--ivhs-ink` | `#111111` | Primary text and dark structure |
| `--ivhs-paper` | `#F5F5F2` | Main light canvas |
| `--ivhs-surface` | `#FFFFFF` | Raised content surface |
| `--ivhs-line` | `#D9D9D2` | Quiet separators and control borders |
| `--ivhs-muted` | `#6B6B66` | Secondary text |
| `--ivhs-accent` | Product-owned | Brand accent and primary action |
| `--ivhs-focus` | Product-owned, high contrast | Keyboard focus indicator |

The shared Duck/Mora desktop theme specifically uses black, white and yellow. That palette is not imposed on products with established identities. KUNGEN retains Quiet Prism; OPlague retains Imperial Blue / Charcoal / Alabaster. Product accents must remain legible in light and dark modes.

Semantic states are consistent across the portfolio: success, warning, danger, information, pending, blocked and disabled. Never communicate a state by color alone; pair color with a label, icon or shape.

### Type

- Product headings use a restrained sans-serif with clear weight contrast; body copy prioritizes long-session readability.
- Code and technical identifiers use a monospaced family with stable glyph widths.
- Numeric measurements, versions, timestamps and financial/time values use tabular numerals where available.
- Avoid all-caps paragraphs, tiny grey metadata and excessively condensed display fonts.
- Do not require a remote font service for a native application to render correctly; provide platform-safe fallbacks.

### Spacing, geometry and surfaces

- Use a 4 px base spacing unit; compose layouts from a small documented scale.
- Use consistent control heights and alignment within each application.
- Reserve rounded corners for grouped content and controls; do not turn every element into a capsule.
- Prefer hairline borders and restrained elevation over stacks of shadows.
- Keep dense technical screens readable through alignment, grouping and whitespace—not by hiding essential data.

### Motion

Use short, predictable motion: approximately 120–180 ms for direct control feedback and 180–240 ms for panel or navigation transitions. Motion must be interruptible, must not block input, and must respect reduced-motion preferences. Avoid parallax, looping decoration and animated background noise.

## 3. Shared interaction grammar

Every product surface should implement the same meanings for the same controls:

- **Primary action:** one visually dominant action per task or panel.
- **Secondary action:** quieter button or text action; never visually competes with the primary action.
- **Destructive action:** explicit verb, affected object, consequence and confirmation.
- **Status:** visible label plus semantic treatment; no color-only status.
- **Navigation:** stable location, clear active item, predictable back/close behavior.
- **Forms:** persistent labels, inline validation, preserved user input after recoverable errors.
- **Empty state:** explain what belongs here and the next useful action; do not fill it with fake content.
- **Loading state:** show progress only when meaningful; preserve layout to avoid visual jumps.
- **Error state:** state what failed, what remains safe and the next recovery step.
- **Offline state:** make local capability and unavailable network-dependent capability explicit. Do not imply an internet connection is required when it is not.
- **Keyboard and assistive technology:** visible focus, logical reading order, named controls and complete keyboard operation for core tasks.

For evidence-driven or privileged workflows, distinguish **inspect**, **plan**, **approve** and **execute** as separate states. Keep the operator's scope and the target object visible until the operation is complete.

## 4. Shared layout patterns

Choose patterns by task, not fashion:

1. **Workbench:** stable navigation + primary work area + optional contextual inspector.
2. **Control plane:** fleet/queue overview + filterable table + selected-item detail.
3. **Research/editorial:** readable article column + contents navigation + evidence/metadata rail when needed.
4. **Timeline/studio:** persistent transport or time context + track/work lanes + focused inspector.
5. **System desktop:** quiet shell chrome + dock/launcher + windows with predictable focus and stacking.

Do not force every product into a dashboard. A code editor, a research page, an audio timeline and an operating-system desktop need different information architectures.

## 5. Responsive and accessibility floor

- Support narrow, medium and wide layouts without horizontal scrolling for ordinary reading.
- On compact screens, collapse secondary navigation and inspectors before shrinking primary text.
- Maintain readable text scaling and do not encode meaning only through position, color, sound or motion.
- Target WCAG 2.2 AA contrast and keyboard/focus expectations for web surfaces; native applications should meet equivalent platform accessibility behavior.
- Use touch targets appropriate to the platform and preserve keyboard/mouse precision on desktop.
- Test at 320 px, 768 px, 1024 px and 1440 px widths where the surface is responsive.

## 6. Documentation and repository presentation

Every top-level README should answer, in this order:

1. What the product is, in one accurate sentence.
2. Who or what it serves.
3. The main supported workflows.
4. Current implementation status and important limits.
5. How to build, run and test it.
6. Links to architecture, user documentation, security and release artifacts.

Use one consistent section grammar, concise tables and genuine screenshots or diagrams. A design specification, roadmap, mockup or preview must be labeled as such—not presented as proof of implementation. Keep badges limited to active, meaningful CI and security checks.

## 7. Engineering contract

- Keep design tokens semantic and centralized. Do not duplicate raw color/spacing values across screens.
- Share behavior and terminology before sharing implementation code; native Win32, Qt, Tk/ttk, browser and CLI surfaces may use different control implementations.
- Reuse components only when their behavior and accessibility semantics match.
- Test empty, loading, error, disabled, offline, permission-denied and success states.
- For risky operations, test cancellation, stale selections, partial failure and recovery.
- Do not add a dependency, background service, remote asset or runtime framework solely to achieve a visual effect.
- Keep local-first behavior local. Network support must be explicit and must not silently leak into offline products or workflows.

## 8. Release acceptance checklist

A product surface is ready for this system when:

- [ ] Its product identity and primary task are obvious in the first screen.
- [ ] Typography, spacing, controls and semantic states follow the shared grammar.
- [ ] Its product accent and established visual identity remain intact.
- [ ] Light/dark or platform-appropriate appearance remains legible.
- [ ] Keyboard, focus, reduced motion and text scaling are addressed.
- [ ] Empty, error, loading, offline and permission states are designed.
- [ ] Destructive or privileged actions explain their scope and require appropriate approval.
- [ ] README claims match code, tests and actual release artifacts.
- [ ] Screenshots show the real current implementation, not an unmarked concept.

---

## 9. Repository-specific application

The shared system is a foundation, not a reason to erase product differences. Apply the relevant product profile in this section and keep domain-specific terminology, safety rules and implementation boundaries authoritative.

### SAM — Safe Auto-Merge Control Plane

**Primary surfaces:** Merge queue, repository fleet view, policy contract, adapters, audit records and CLI output.

**Identity direction:** Use a compact operations-console language: calm neutral canvas, clear queue hierarchy, aligned repository/PR metadata, explicit freshness timestamps and unmistakable gate states. Visualize dependencies only when they improve decisions. Pending, failed, skipped, missing and blocked checks must remain distinct; avoid green-only success storytelling and never hide why a PR is ineligible.

**Must preserve:** The fail-closed eligibility contract, human approval boundaries and the distinction between requesting auto-merge and GitHub actually completing a merge.

