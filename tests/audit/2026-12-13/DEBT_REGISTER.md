# Technical debt register — SAM

Snapshot: 2026-12-13 UTC. This is an evidence-backed working register, not a claim that the entire codebase has been semantically audited.

## P0 — critical

None confirmed in this pass. This does not guarantee that no P0 exists outside the inspected files and CI runs.

## P1 — blocking

- [P1 #29](https://github.com/Ivan-VHS/SAM/issues/29) — latest polyglot check run has 16/17 checks successful; Reaper canonical policy parser remains blocked on Reaper/main. [P1 #31](https://github.com/Ivan-VHS/SAM/issues/31) — enforce main-branch PR/review/required checks. [PR #20](https://github.com/Ivan-VHS/SAM/pull/20) remains draft.

## P2 — important

- Add SECURITY.md for privileged adapter operations, least privilege and confidential reporting in this audit PR.

## P3 — maintenance / polish

Not classified yet. Defer P3 assignment until ownership, canonical documents, dependency graphs and active code paths are reviewed.

## Evidence boundary

No P0 is confirmed. P3 refactoring is deferred until the policy core and conformance contracts are stable.

Every item needs an owner, acceptance criteria and a test or review artifact before closure.
