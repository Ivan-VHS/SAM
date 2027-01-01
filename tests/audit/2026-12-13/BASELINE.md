# Repository audit baseline — SAM

- Snapshot: 2026-12-13 (UTC)
- Base: `main`
- Git tree SHA: `6793c03eb14c058eede25e5268ae266f9e6d94ff7a1532cc3c79a190cf36d5a0`
- Inventory: 161 tracked files; 41 directories; 202 total entries.
- Project profile: Safe auto-merge control plane. Reaper owns the canonical policy; GitHub/Bash adapters perform bounded side effects; language adapters must satisfy the same conformance contract. Malbolge remains non-production archival/sentinel material.

## Inventory interpretation

The CSV lists every tracked file in the captured tree. The owner area and role are provisional path/extension hints, not confirmed named ownership. Lifecycle remains `REVIEW_REQUIRED`, component relationships `UNMAPPED`, and risk `UNASSESSED` until code, policy, documentation, build graph, workflows and runtime use are inspected. A repository file is not automatically an active production component.

## Governance and CI snapshot

- Existing playbook PR: [#26](https://github.com/Ivan-VHS/SAM/pull/26).
- Main ruleset: Active ruleset blocks deletion only; no required status-check or review rule is enforced.
- CI snapshot: 17 of 17 reported checks failed in the current polyglot-contracts run; failures span Reaper policy, Rust graph, Go, TypeScript, C11, PostgreSQL and several other language adapters.
- Main is not release-safe until required checks are mapped to real critical paths and enforced.

## Ten-stage ledger

| Stage | State | Closure evidence |
|---|---|---|
| I. Main protection | BLOCKED | Active PR/review/check rules, bypass and admin policy verified |
| II. File inventory | STRUCTURAL PASS; SEMANTIC OPEN | Named owner, purpose, lifecycle and file relationships |
| III. Canonical documents | OPEN | Single approved policy/spec per subsystem |
| IV. Implementation consolidation | OPEN | Verified duplicate/conflict evidence, parity tests and migration receipts |
| V. Architecture | OPEN | Stable subsystem boundaries and dependency ownership |
| VI. Documentation | OPEN | README, spec, runbook, security, changelog and localization parity |
| VII. CI | BLOCKED | All critical language, build, test, security and packaging checks green |
| VIII. Security/IP | OPEN | Third-party/license, secret-history, permissions and supply-chain review |
| IX. Technical debt | OPEN | Confirmed P0–P3 issues, owners and acceptance criteria |
| X. Release | BLOCKED | Independent review, required checks, approved merge and reproducible tag/artifacts |

## Next actions

1. Configure enforceable default-branch protection and require the complete contract suite; do not merge while any policy or adapter test fails.
2. Convert provisional path areas to named ownership; map every language adapter and policy contract to conformance fixtures.
3. For Kungen, add documentation build, link, schema and editorial validation as required checks; verify release artifacts before publication.
4. Keep production and archival code roles explicit; no broad source rewrite based only on directory names.
5. Finish IP, licensing, safety and external-claim verification before creating a versioned release.


## Remediation tickets (deep CI inspection)

- P1: [#29 — SHA-256 checkout and five remaining contract failures](https://github.com/Ivan-VHS/SAM/issues/29).
- Existing proposed checkout fix: [PR #20](https://github.com/Ivan-VHS/SAM/pull/20), still draft; its observed run has 5 remaining failing jobs (schema, Go source syntax, Kotlin entry point, Reaper CLI contract and jq input).


## Main-branch protection remediation

- P1: [#31 — enforce default-branch review and required CI protection](https://github.com/Ivan-VHS/SAM/issues/31). This issue is an administrator action; branch protection/ruleset writes are not available through the connected GitHub integration in this session.


## Security policy

Added `SECURITY.md` in this audit branch to define private vulnerability reporting, safe evidence handling and project-specific security invariants. GitHub private vulnerability reporting is conditional: use it only when the repository setting is enabled; no contact address or response-time guarantee is invented.


## Latest SAM polyglot CI recheck

- Updated [PR #20](https://github.com/Ivan-VHS/SAM/pull/20) now passes the Go queue coordinator, Bash syntax/policy test, Kotlin state-machine, and schema/provenance checks observed on run [49124105507](https://github.com/Ivan-VHS/SAM/actions/runs/49124105507).
- The Bash/Lua failure from the preceding run was resolved by setting `LUA_PATH` to the repository's `lua/` module directory; the next run reports that job green.
- Remaining blocker: the Reaper policy parser still fails because `Reaper/main` does not yet contain the missing CLI flags. The fix is proposed in [Reaper PR #844](https://github.com/Ivan-VHS/Reaper/pull/844), but its workflows are awaiting GitHub Actions approval (`action_required`) and it is not merged. Keep SAM PR #20 in draft until that dependency and all other checks pass.
- Issue: [#29](https://github.com/Ivan-VHS/SAM/issues/29).


## Technical debt register

See [`DEBT_REGISTER.md`](DEBT_REGISTER.md) for confirmed P1 blockers, P2 follow-up work and the evidence boundary for P0/P3 classification.
