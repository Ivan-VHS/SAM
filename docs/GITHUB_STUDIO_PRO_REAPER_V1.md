# SAM GitHub Studio Pro — Reaper module v1

## Purpose

This module ports the uploaded GitHub Studio Pro workbench into SAM's canonical Reaper contract layer. It describes seven workbench areas: repository overview, pull requests and Chrono-Diff, Git worktree planning, automation idea matrix, CI invariants, activity, and settings.

The source HTML was a browser-side prototype. It kept repository fixtures in JavaScript memory and simulated PR status updates, worktree creation/check/removal, and CI audit results locally. Those prototype behaviors are **not** treated as GitHub operations in this port.

## Files

- `reaper_ecosystem/github_studio_pro_v1.rpr` — exported policy, data-shape, risk, worktree, matrix, evidence, navigation, and dispatch contracts.
- `tests/github_studio_pro_smoke_v1.rpr` — executable conformance smoke test.
- `Makefile` — `test-reaper` checks and executes the module fixture.
- `.github/workflows/polyglot-contracts.yml` — CI validates and executes the smoke test using the pinned Reaper reference runtime.

## Contract surfaces

- **Navigation and capabilities:** page identifiers, page capability mapping, and registered UI component names.
- **Action boundary:** scope-bound dispatch, explicit confirmation, repository allow-list admission, and human approval for auto-merge requests.
- **Pull requests:** validated 15-field PR records, SHA validation, status/risk constraints, and deterministic auto-merge gate decisions.
- **Chrono-Diff:** normalized friction inputs and a transparent weighted heuristic: 0.35 uncertainty, 0.30 irreversibility, 0.20 normalized blast radius, and 0.15 entropy penalty. The result is a heuristic score, not a model confidence claim.
- **Worktrees:** validation plus host-operation plans. The module never runs Git and never claims that a worktree was created, tested, or removed.
- **Idea matrix:** source-aligned option catalogs and default selection. The default is 48 combinations; output is bounded to 24 ideas. The prototype's decorative “28K+” label is not used as a computed result.
- **CI invariants:** invariant definitions and evidence-bearing results. Missing or malformed host evidence is always `unverified`, never `pass`.
- **Manifest:** stable navigation, UI components, default read-only mode, risk thresholds, and forbidden actions.

## Integration boundary

The RPR module is a pure policy/contract layer. It does not make HTTP requests, access credentials, execute shell commands, mutate GitHub, create local worktrees, run CI, or write repository files. SAM's trusted host/controller adapters must:

1. Resolve the target repository from SAM's configured allow-list rather than PR text or user-controlled fixture data.
2. Fetch current PR/check/review/thread state from GitHub immediately before evaluating a decision.
3. Match approvals to the exact current head SHA and enforce the repository's canonical merge policy.
4. Ask GitHub to enable auto-merge only after all required gates and explicit human confirmation; GitHub remains responsible for final merge execution.
5. Run worktree and CI commands in a bounded local worker and return verifiable evidence references.
6. Keep credentials out of RPR input records, CLI output, logs, and exported idea data.

The module deliberately contains no `merge-now`, force-push, branch deletion, check bypass, or review bypass action.

## Verification

Run:

```sh
python -m reaper --check reaper_ecosystem/github_studio_pro_v1.rpr
python -m reaper --check tests/github_studio_pro_smoke_v1.rpr
python -m reaper tests/github_studio_pro_smoke_v1.rpr
make test-reaper
```

The SAM Reaper CI job installs the pinned Reaper reference runtime and runs the same checks. A successful `--check` establishes parser/semantic acceptance for that source; it does not imply that a future GitHub or worktree host adapter is installed or operational.
