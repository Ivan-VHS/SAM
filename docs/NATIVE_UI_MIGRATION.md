# Native UI migration — SAM

**Branch:** `native-ui/migration-20261228`  
**Inventory:** 5 HTML, 14 CSS, 12 JavaScript and 6 TypeScript files.

## HTML entry points

- `PROJECT_ATLAS.html`
- `control-center/index.html`
- `mini-apps/index.html`
- `site/index.html`
- `ui/index.html` — Merge Control Room.

## Native destination

- **C# / .NET 10 / WinForms:** the Merge Control Room is being moved to a native Windows application.
- **Policy ownership:** the UI calls the existing `Sam.Policy.MergeQueueGate`; it must not contain a second copy of merge-eligibility rules.
- **Data boundary:** local fixture import/export remains clearly labelled as offline data. No GitHub write or merge action is exposed by the desktop UI.
- **Atlas/site/docs:** move static information to Markdown/JSON and static previews to SVG/PNG.

## Acceptance criteria

Fail-closed evaluation, approval and review-thread visibility, CI status, risk classification, JSON import/export, deterministic audit output, keyboard navigation and screen-reader labels. An eligible row is a policy result only; it is not proof that GitHub will merge a PR.

**Status:** native C# control-room project added in this migration branch; GUI build is verified by the Windows workflow before the old page is retired.
