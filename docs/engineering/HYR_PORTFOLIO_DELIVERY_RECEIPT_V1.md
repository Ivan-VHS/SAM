# HYR portfolio delivery receipt v1

**Owner:** SAM delivery control plane  
**Policy authority:** Reaper portfolio work order  
**Product authority:** each repository and its branch protections

## Purpose

A cross-repository engine consolidation is not complete because a commit was accepted. SAM should collect immutable evidence that every repository's task artifact is present on its declared default branch and that the central Reaper work order refers to the same task ID.

## Receipt fields

A delivery receipt should record:
- schema and task ID;
- exact owner/repository and default branch;
- repository HEAD commit SHA observed;
- task-record SHA and the task ID parsed from it;
- each deliverable's repository-relative path, blob SHA and byte size;
- commit or pull-request reference that introduced the artifact;
- local portfolio action URL and observed conclusion;
- global Reaper work-order gate URL and observed conclusion;
- observation timestamp and actor.

A missing or unavailable CI result is pending evidence, not success. A commit SHA must be checked against the current branch before delivery is declared.

## Safe orchestration

- Use the repository's current default branch and optimistic expected-head checks.
- Never force-update a protected ref or bypass GitHub branch protection.
- Never merge because an API accepted a request; reconcile the actual PR/merge state.
- Keep one idempotency key per repository/task/deliverable operation.
- Retry only operations whose effects are known and safe to repeat.
- Preserve an audit entry for partial success and branch races.

## Acceptance for the HYR task

All 13 task records must use one task ID. Reaper's work order must have exactly 13 unique rows matching the canonical repository set. Every row must declare a concrete artifact and evidence. SAM may report delivery receipts and workflow observations; Reaper's gate remains the authority for the global portfolio result.

## Current boundary

This document defines the receipt contract. It does not claim that a workflow has already run or that any merge was performed.
