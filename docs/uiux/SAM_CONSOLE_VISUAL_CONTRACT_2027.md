# SAM — Console Visual Contract 2027

SAM is a CLI / GitHub automation control plane, not a desktop GUI. Its live working surface is the terminal; GitHub Actions and pull-request review pages remain platform-owned.

## Console hierarchy

- `[FLEET-AUTOMERGE]` — yellow section/context label for the current repository scan.
- `[ELIGIBLE]` — yellow emphasis for an eligible dry-run action; the exact command remains visible.
- `[SKIP]` — neutral explicit result with the precise reason the PR was not eligible.
- `[REQUESTED]` — neutral confirmation that an auto-merge request was sent to GitHub.
- `[ERROR]` — distinct error label on stderr.

## Accessibility and output behavior

- Color is enabled only for an interactive terminal.
- `NO_COLOR`, `TERM=dumb`, CI output capture and stdout/stderr redirection disable ANSI presentation.
- Every state includes a textual label; color is never the only carrier of status.
- Long reasons retain repository / PR identity, current head, expected head, base, mergeability and failure context.
- No spinner or progress animation is used for checks whose completion is not yet observed.

## Safety boundary

This is a presentation-only change. It does not change the PR eligibility policy, approval requirements, required checks, final snapshot validation, or `gh pr merge --auto` behavior. SAM does not gain a GUI, automatic merge authority, or permission to bypass review or branch protection.
