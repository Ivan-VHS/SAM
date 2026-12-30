## Change summary
What user-visible or system-level behavior changes?

## Scope and ownership
- Affected surfaces/modules:
- Cross-repository dependencies:
- Compatibility or migration notes:

## Verification
- [ ] Relevant tests/builds pass.
- [ ] Failure and boundary cases are covered.
- [ ] Documentation and release claims match the implementation.
- Exact commands and CI links:

## Design & UX review (required when a user-facing surface changes)

**Design impact:** (choose `UI` or `None`)  
**Surface(s) / affected screen(s):**  
**Evidence (screenshots, recording, test output, or justified N/A):**  

<!-- DESIGN_REVIEW_CHECKLIST:START -->
- [ ] **DR-01 Contrast and semantic color:** text, controls, overlays and status cues remain legible.
- [ ] **DR-02 Visual hierarchy and noise:** composition is clear; palette, tags and translucency stay controlled.
- [ ] **DR-03 Typography and localization:** glyphs, wrapping, numeric alignment, long content and 200% zoom are checked.
- [ ] **DR-04 Interaction and accessibility:** real controls, visible focus, keyboard order/shortcuts and 44×44 pt touch targets are checked where applicable.
- [ ] **DR-05 Product states and recovery:** loading, empty, error, disabled and success states plus safe retry/undo are covered.
- [ ] **DR-06 Motion:** Reduce Motion is respected and animation never blocks input.
- [ ] **DR-07 Responsive and performance:** supported compact/wide layouts, 16:9 4K/1080p, DPI scaling and long-content behavior are checked.
- [ ] **DR-08 Evidence and trust:** screenshots/tests or justified N/A are supplied; privacy, fallback and content provenance are checked.
<!-- DESIGN_REVIEW_CHECKLIST:END -->

See [DESIGN_REVIEW.md](../DESIGN_REVIEW.md) for the complete criteria, matrix and review protocol. For non-UI changes, set Design impact to `None` and explain briefly if the changed paths look like UI sources.


**Required running-app screenshot:** For visible UI changes, attach an actual screenshot of the built/running application showing the changed screen and state. A Figma frame or SVG concept alone is not evidence.

**Independent reviewer:** for visible UI changes, require an APPROVED review from someone other than the PR author on the current PR head commit. Approvals on earlier commits do not count.
