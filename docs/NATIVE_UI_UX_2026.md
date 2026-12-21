# SAM — Native Terminal UX Standard 2026

## Product surface
SAM is a safe auto-merge policy and queue orchestrator. Its authoritative interaction surface is the CLI / GitHub adapter, not a desktop GUI. Do not add a decorative desktop window or suggest that a visual dashboard exists until a real operator workflow and data contract are implemented.

## Visual system — IVHS Triad 22
For terminals that support colour, use black/white/yellow only for brand emphasis: yellow for primary prompts and selected actions, black/white for text and structure. Respect NO_COLOR, monochrome terminals and user colour preferences. Never use colour as the only status signal: every state has a textual token such as READY, BLOCKED, WAITING, DRY RUN, FAILED or QUEUED.

## Information architecture
1. Fleet summary: configured repositories and current run mode.
2. Repository table: repository, branch, open PRs, blockers, checks and review state.
3. PR inspection: title, changed files, check summary, approvals, unresolved threads and policy decisions.
4. Queue preview: deterministic order, dependency constraints and reasons for blocked entries.
5. Execution: explicit dry-run by default, a full plan/diff preview and an auditable request for GitHub auto-merge.
6. Run report: per-repository outcomes, retryable errors and audit reference.

## Interaction contract
- Default to DRY_RUN=1; no mutating network request is implied by inspection.
- Fail closed when check/review/ruleset data are absent, pending, failed, cancelled or ambiguous.
- Never invoke immediate merge when the policy requires GitHub auto-merge.
- Before enqueue/auto-merge requests, print exact repository, PR, head/base SHA and unmet conditions; require explicit operator confirmation.
- Support --no-color, NO_COLOR, stable exit codes, line-oriented output, terminal resizing and Ctrl+C cancellation.
- Keep logs free of tokens/secrets; never echo credentials or sensitive environment values.

## Implementation boundary
The Bash/GitHub adapter is the only component with network side effects. Reaper remains the canonical readable policy; language adapters stay contract-equivalent. Do not add a new GUI runtime for a CLI-only project.

## Acceptance checks
Run make test-all where dependencies are installed, make fleet-dry, shell syntax checks, no-colour output checks, fail-closed policy fixtures, idempotency and cancellation tests. Validate that dry-run emits no mutating GitHub request.
