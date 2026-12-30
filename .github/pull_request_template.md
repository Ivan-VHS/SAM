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

## Ivan-VHS / Infernal Systems review

- [ ] The shared IVAN_VHS_STYLE_MANIFESTO.md and repository SYSTEM_CONTEXT.prompt were followed.
- [ ] Existing subsystem owners and contracts were reused before proposing new modules or parallel implementations.
- [ ] Local architecture, safety, security, license, API/ABI and resource-bound contracts remain intact.
- [ ] Side effects, failure paths, determinism and maturity claims are explicit and supported by evidence.
- [ ] Tests and documentation are synchronized with the affected behavior.
- [ ] User-facing changes preserve hierarchy, contrast, accessibility and the repository's design tokens.
- [ ] No secrets, biometric details or unrelated personal data were added.
