# Design Review Standard

**Status:** mandatory review contract for user-facing interface changes  
**Owner:** repository maintainers  
**Applies to:** desktop, web, mobile, control-center, documentation sites, visual assets and interactive prototypes

This document turns the repository's 200-point design inventory into a repeatable review gate. It is a review standard, not a claim that every listed pattern is implemented. Apply the criteria that match the changed surface; record a justified "not applicable" where a platform cannot support a criterion.

## 1. Merge blockers

A UI-changing pull request must not be approved while any of these conditions is true:

1. **Unreadable content.** Text, controls or critical status information fail the project's contrast target or become unreadable over images, gradients, textures or translucent layers. Use WCAG AA as the baseline; aim higher where practical. Never communicate status by color alone.
2. **Uncontrolled visual noise.** Competing accents obscure the primary action; nested translucency exceeds two layers; charts use more than 5–7 simultaneously distinguishable series colors without a clear reason; tags become decorative confetti.
3. **False or inaccessible controls.** Decorative marks look clickable, focus is invisible, keyboard order is broken, or a touch target is smaller than 44×44 pt without a documented platform exception.
4. **Missing product states.** A changed flow lacks a meaningful loading, empty, error, disabled and success state where those states can occur. Errors must explain what happened and the next safe action.
5. **No motion/accessibility fallback.** Essential interaction depends on animation, reduced-motion preferences are ignored, or animation blocks input.
6. **Unproven responsive behavior.** The changed surface clips or becomes unusable at supported sizes, high-DPI scaling or 200% text zoom.
7. **Broken trust.** A button is inert, an operation reports success before it succeeds, destructive work has no safe recovery, or permission/privacy indicators are misleading.
8. **No review evidence.** The PR omits the affected screen/state, test evidence or a clear explanation of why visual evidence is not applicable.

A blocker must be fixed or explicitly narrowed by the responsible reviewer before approval. A checkbox is an attestation, not a substitute for inspecting the evidence.

## 2. Eight required PR attestations

The PR template and `.github/workflows/design-review.yml` use these stable IDs. For a UI change, all eight boxes inside the marked checklist block must be checked.

| ID | Required review |
|---|---|
| DR-01 | Contrast, legibility, semantic color and non-color status cues are checked in the affected themes and media backgrounds. |
| DR-02 | Hierarchy, composition, chart palette and translucency stay controlled; the primary action is immediately discoverable. |
| DR-03 | Typography, Cyrillic/Latin glyph coverage, numeric alignment, wrapping, 200% zoom and long-content extremes are checked. |
| DR-04 | Real controls are distinguishable; keyboard/focus/Tab order and applicable shortcuts work; touch targets meet 44×44 pt. |
| DR-05 | Loading, empty, error, disabled and success states are covered; errors offer a safe next action and destructive changes can be undone or recovered. |
| DR-06 | Motion is coherent and brief; Reduce Motion works; input is never blocked by animation. |
| DR-07 | Supported compact and wide layouts, 16:9 4K (3840×2160) and 1080p, DPI scaling and performance are checked. |
| DR-08 | Screenshots/recordings and test output are linked, or a reasoned not-applicable note is supplied; privacy, media fallback and content provenance are checked. |

Non-UI PRs do not need to complete this checklist. The gate detects common UI paths and file types, and also accepts an explicit `**Design impact:** UI` declaration for less conventional layouts.

## 3. Review matrix — 200-point source inventory

| Area | Source points | What reviewers inspect | Acceptance signal |
|---|---:|---|---|
| Color, light and contrast | 1–22 | Layer depth, semantic accents, gradients, image-derived palettes, chart colors, glass contrast, color-space handling | Text remains legible; layers are distinct by tone; accents have consistent meaning; no status depends on hue alone |
| Typography and text rhythm | 23–42 | Font metrics, heading hierarchy, tabular figures, line length, leading, mixed scripts, truncation and scaling | No missing glyphs or width jumps; reading measure is comfortable; 200% zoom preserves layout and meaning |
| Graphic variety and composition | 41–68 | Bento/asymmetric layouts, shape vocabulary, card roles, collage crops, negative space, illustration rhythm, visual anchor | Screens are not monotonous; variety serves task hierarchy; decoration does not compete with work |
| Texture, materials and depth | 69–86 | Material choice, shadows, transparency, grain, hairlines, z-order and image/text separation | One coherent light source; no more than two translucent layers; text has a stable readable backing |
| Animation and micro-interaction | 87–108 | Spring response, transitions, stagger, drag feedback, reduced motion, refresh-rate behavior and input responsiveness | Motion communicates state, is not required to understand/use the UI, and never delays input |
| Navigation, architecture and ergonomics | 109–130 | Location clarity, command palette, keyboard order, reachability, split view, undo, focus, clickable boundaries | Users can locate, operate and exit a task predictably with pointer, keyboard and touch where supported |
| Speed and responsiveness | 131–148 | Skeleton geometry, startup, virtualization, progressive media, cancellation, autosave, sync status and errors | No avoidable layout shift or frozen UI; progress is truthful; long operations can be cancelled or recovered |
| Content, media and visual scenarios | 149–166 | Cropping, aspect ratios, metadata, before/after, galleries, media players, drag/drop, broken-asset fallback and export | Media remains understandable at different sizes; missing assets fail gracefully; source and output metadata are clear |
| Intelligence, personalization and agency | 167–184 | Contextual help, preview-before-apply, semantic search, criticism mode, workspace profiles, privacy/local mode and AI opt-out | Suggestions are explainable and reversible; users retain control; AI actions show a diff/preview before applying |
| Trust, ethics and long-term comfort | 185–200 | Dark patterns, permission indicators, privacy states, changelog, OS preferences, accessibility, visual hygiene and ownership | No deceptive controls or visual spam; accessibility preferences are respected; user-visible capabilities match reality |

**Source mapping note:** the inventory has overlapping point references by design (for example, #41 appears in composition and #41–#48 in the graphic-variety group). Review the numbered source inventory itself when a precise individual point matters.

## 4. Practical test protocol

Run the checks relevant to the changed surface and record the result in the PR:

1. **Three-second scan:** blur or hide body copy. The primary action and screen zones should still be obvious.
2. **Extremes:** test an empty slot, a long list (12+ items), a 64-character title, long localized text, and a fully populated layout.
3. **Viewport and density:** check 3840×2160 and 1920×1080 at 16:9 where desktop is supported; also test the smallest supported window/viewport. Check 100%, 150% and 200% scaling as applicable.
4. **Accessibility:** use keyboard-only navigation; inspect visible focus, Tab order, semantic labels, contrast, non-color status cues and 200% text zoom. Check touch targets on touch surfaces.
5. **States and failure:** exercise loading, empty, error, disabled, success, cancellation, retry and undo/recovery paths.
6. **Motion and performance:** enable Reduce Motion; verify input remains available; inspect long lists, media loading and expensive operations for jank or layout shift.
7. **Theme and media:** test supported light/dark/high-contrast modes and text over every changed image/gradient/material.
8. **Evidence:** attach screenshots for affected screens and important states, or explain why a screenshot cannot demonstrate the change. Link the exact tests/CI runs.

## 5. Project-specific interpretation

- **Desktop/IDE/workbench:** include keyboard-first use, dense and compact layouts, window resizing, HiDPI, long paths and error/recovery dialogs.
- **Audio/creative tools:** include timeline/transport/BPM numeric stability, waveform contrast, selection/drag states, playback/processing feedback and safe export behavior. Do not claim real-time behavior from offline processing.
- **OS/control-center surfaces:** distinguish kernel, host desktop, browser and user-space capabilities. The UI must not imply that a host-side mock is a native kernel feature.
- **Research/documentation sites:** prioritize reading comfort, math/code legibility, navigation, source attribution, responsive figures and accessible diagrams.
- **Training/visual atlases:** use accurate captions and provenance; visual emphasis must not turn an unverified claim into an authoritative instruction.

## 6. Merge and CI policy

The `design-review-gate` job:

- runs for pull requests;
- identifies common UI paths and interface asset types;
- runs a self-test of its path/checklist logic;
- skips the attestation requirement for PRs with no detected UI surface unless the PR explicitly declares UI impact;
- fails a UI PR if the marked checklist is missing or any DR-01…DR-08 item is unchecked.

The workflow validates that the review attestation is present. It **does not** calculate WCAG contrast, judge composition, inspect screenshots or certify visual quality; a human reviewer must do those things.

To make the workflow a genuine merge blocker, repository maintainers must add the exact check name **`design-review-gate`** to the required status checks in the target branch ruleset/protection policy. Adding a workflow alone creates a check but does not make that check required by GitHub branch policy.

## 7. Ready-to-use review comment

```text
Design review: PASS / CHANGES REQUIRED

Surface(s):
Evidence:
Viewport/theme/state coverage:
Accessibility and keyboard/touch result:
Reduce Motion result:
Loading/empty/error/success result:

Blockers:
- [ ] None
- [ ] Contrast/readability
- [ ] Visual hierarchy/noise
- [ ] Typography/localization/zoom
- [ ] Interaction/focus/touch
- [ ] Missing states/recovery
- [ ] Motion/performance
- [ ] Responsive/HiDPI
- [ ] Privacy/content/evidence

Decision: APPROVE / REQUEST CHANGES
Reviewer:
```


## 6. UI non-regression firewall

The detailed mandatory standard is [UI_NON_REGRESSION_POLICY_V1.md](docs/UI_NON_REGRESSION_POLICY_V1.md). For every visible UI addition or modification, attach a screenshot of the running application for the changed screen/state and complete DR-01…DR-08. A static concept image is not implementation evidence. A screenshot is not required for deletion-only cleanup or non-visual documentation/policy edits.

The `design-review-gate` runs `.github/scripts/ui_quality_gate.py`. It rejects retired Pytyliki workstation source paths and screen fingerprints, requires review attestations and live screenshot evidence for visible UI changes, and runs a self-test on every PR.
