# UI Non-Regression Policy v1

**Status:** mandatory PR gate for every user-facing interface change.  
**Scope:** desktop, native, web, mobile, application shells, control rooms, visual assets and interactive prototypes.

This policy prevents rushed, unreviewed or visually incoherent interfaces from becoming the next shipped surface. It does not force every product into the same layout: each product keeps its own task model and approved design language.

## 1. No implementation before a clear design direction

A new or substantially reworked screen must have a named design direction and a reviewable visual reference before implementation. The reference may be a Figma frame, a reviewed local mockup or a carefully annotated existing screen. It must describe the product task, the information hierarchy and the primary action. A raw prompt, a collection of unrelated widgets or an unreviewed generated mockup is not an approved design direction.

The implementation must be checked against the reference after it is running. The approved reference is not a substitute for a working application.

## 2. Visual floor — merge blockers

Reject a screen or flow that contains any of these defects:

1. **No hierarchy:** primary and secondary actions look equally important; there is no clear reading order or task focus.
2. **Button-wall layout:** rows of unrelated full-width buttons replace navigation, grouping or context-aware actions without a strong task reason.
3. **Dead space:** an oversized blank console, log, panel or empty canvas dominates the window when the current task does not need it.
4. **Uncontrolled density:** labels are too small, values are detached from units, text is clipped, or long/localized content breaks the layout.
5. **Visual noise:** competing accent colors, decorative badges, heavy gradients, excessive glass/blur, unnecessary shadows or perpetual motion compete with real content.
6. **Fake functionality:** controls are inert, demo data is presented as live state, progress is fabricated, or actions claim success before the operation succeeds.
7. **Inaccessible operation:** no visible focus, broken keyboard order, color-only status, unreadable contrast or ignored reduced-motion preference.
8. **Unproven layouts:** the interface only works at one fixed size and has no evidence for the supported compact/wide window, DPI or viewport range.
9. **Unclear recovery:** empty, loading, error, disabled and success states are missing where applicable; failures do not give a safe next step.
10. **Unreviewed appearance:** the PR changes a visible surface but provides no screenshot of the running product or no test evidence.

A clean screen is not automatically a good screen. It must make the product's real job obvious and remain useful with real data, long values and failures.

## 3. Product-specific layout, shared quality

- Preserve each product's own visual identity; do not apply one product's palette or layout wholesale to another.
- Use the repository's canonical semantic design tokens. New one-off palettes require a separate design review.
- Choose layout by task: editor, audio workstation, evidence inspector, OS desktop, launcher and research reader need different information architectures.
- Use a consistent spacing rhythm, readable typography, aligned numeric data and clear grouping.
- Keep charts, logs, measurements and diagnostics grounded in real model data, with units and accessible textual equivalents.
- Keep destructive and privileged operations explicit, capability-gated and visually distinct from read-only actions.

## 4. Required PR evidence

For every added or modified visible UI source, theme/token file or visual asset, the PR must include:

- all eight DR-01…DR-08 checklist items checked in the marked review block;
- at least one screenshot of the **running application** showing the changed screen/state, attached to the PR or committed under a screenshots/ directory;
- the exact relevant UI, native build, accessibility or visual-regression test result;
- the affected screen(s), supported window/viewport and design reference;
- at least one `APPROVED` review from a non-author human GitHub `User` account (not a bot), whose `commit_id` matches the current PR head. Author approvals, bot approvals and approvals on earlier commits do not satisfy the gate.

A static mockup or SVG concept does not prove that the native application renders correctly. UI-only deletions and non-visual policy/documentation changes do not need a new screenshot.

## 5. Automated regression firewall

The `.github/scripts/ui_quality_gate.py` check is fail-closed. It:

- blocks the retired Pytyliki Processor Systems Workstation source paths and distinctive screen fingerprints;
- rejects renamed copies of the retired artifacts;
- detects common UI source and design-token changes even when they are not under a directory named `ui/`;
- requires the DR-01…DR-08 attestations and real screenshot evidence for visible UI modifications;
- permits removal-only cleanup without forcing a new screenshot.

Do not weaken, skip or rename this check to get a visual change merged. Update the policy only through a reviewed PR with tests for both accepted and rejected cases.

## 6. Required merge protection

Repository administrators must configure the `design-review-gate` status check as **required** for the protected default branch, alongside the relevant build/test checks, and require at least one human review for UI changes. A workflow that runs but is not a required branch-protection check is advisory, not a merge blocker.

The gate rejects approvals from the PR author and GitHub bot accounts, and accepts only a human `User` review tied to the current head commit. The gate is a practical enforcement layer, not a mathematical guarantee. Protected-branch settings remain the final authority for preventing a bypass. The `design-review-gate` status must be configured as required on the protected default branch, with at least one human approval required.
