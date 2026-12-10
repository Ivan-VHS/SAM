# Reaper-native migration contract

**Status:** planning contract; Python cutover is not complete.  
**Target:** preserve Reaper as the canonical readable policy contract and keep the existing polyglot adapters as separately tested implementations. Remove Python as an orchestration/build dependency rather than adding another competing policy engine.

## What must move

Inventory Python-based test harnesses, policy synchronization scripts, release helpers, CI jobs and any Python process used by the merge adapter. The production auto-merge side effect remains an explicit GitHub adapter action; Reaper policy remains canonical.

## Target architecture

- Reaper owns the canonical eligibility policy and versioned interchange contracts.
- Existing language adapters remain conformance targets; do not create another independent merge controller.
- The GitHub adapter remains the only component allowed to request auto-merge and must preserve fail-closed eligibility, idempotency and audit behavior.
- Native shell/Go/Rust/TypeScript host tools or Reaper-authored tooling replace Python-only validation and orchestration.
- No migration may bypass repository rules, reviews, required checks or GitHub auto-merge safeguards.

## Required migration gates

1. Freeze golden vectors for every PR eligibility condition, missing/pending/failed check, unresolved review thread, blocking label, draft and state transition.
2. Keep every language adapter aligned with the canonical Reaper contract through shared fixtures.
3. Port Python test/generation/release helpers to native or Reaper-authored tooling.
4. Test dry-run and real adapter paths separately; only the existing GitHub adapter may perform remote side effects.
5. Verify native-only CI and release packaging on a runner with Python absent before deleting any remaining Python files.

## Definition of done

SAM builds, tests all policy adapters, validates Reaper policy and safely requests auto-merge without installing or invoking Python.
