# SAM Polyglot Architecture

## Contract ownership

`contracts/merge_gate.v1.json` defines shared requirements. `policy/merge_queue_policy.rpr` is the canonical human-readable Reaper contract. Native modules implement the same decision for integration and conformance testing.

The GitHub CLI adapter in `scripts/fleet_automerge.sh` is the only component that requests remote auto-merge. Other language modules are local policy / queue primitives; they do not authenticate to GitHub or mutate repository settings.

## Permission model

The SAM repository currently enables GitHub auto-merge and exposes squash, merge and rebase. The `main` branch is unprotected, and the active repository ruleset named `SAM` currently has no rules. Therefore there is no configured `non_fast_forward` restriction and force-push is permitted by the live repository configuration.

The Reaper contract and JSON contract record that permission explicitly. SAM never invokes `git push --force`, `git push --force-with-lease`, GitHub's update-ref force flag, or a branch deletion API.

To change the permission later, configure branch protection / repository rulesets in GitHub. A ruleset containing the `non_fast_forward` rule blocks force-push. Do not infer force-push permission from `allow_auto_merge`: they are separate controls.

## Runtime roles

- C#: risk classification, human-review gate and repository capability model.
- C++20: native policy-parity implementation and deterministic unit tests; does not call GitHub or mutate repository state.
- TypeScript: gate evaluation and deterministic speculative build-plan keys. The key is not a Git tree or commit SHA.
- Go: queue admission and monotonic-prefix failure bisection.
- Rust: queue admission and reverse dependency closure.
- Kotlin: PR lifecycle and evidence state machine.
- Swift: repository methods and evidence evaluator.
- PHP: webhook payload arbiter; missing fields reject.
- SQL: PostgreSQL target registry, idempotent merge receipts and audit trail.
- Bash: GitHub CLI fleet adapter; only requests `--auto`.
- Lua: bounded token-bucket rate limiter.
- Zig: fixed-capacity speculative slot state machine.
- Haskell: pure queue eligibility function.
- Erlang: isolated GenServer queue gate.
- Malbolge: educational sentinel source; static validation only.
- Reaper: canonical policy declaration parsed by the Reaper reference CLI.

## Force-push policy

Force-push permission is enabled at repository level. It is not a merge method and is not needed for auto-merge. Use it only when the branch owner intentionally needs to replace branch history. Never force-push protected release history or use force-push to bypass review / CI.

## Fail-closed behavior

A PR is not queued if its checks are missing, pending, failed, cancelled, or not uniformly successful; if review approval is absent; if threads remain unresolved; if a blocking label is present; or if auto-merge intent is absent. The GitHub rules and queue remain the final enforcement layer after SAM requests auto-merge.

## Native implementation parity

C# and C++20 implement the same fail-closed merge-queue gate contract. The C++ implementation is a host-side conformance target built with CMake and strict warnings; its tests cover eligibility, CI, review, blocking labels, Conventional Commit titles, risk tiers and repository merge-method policy. It does not perform GitHub network operations or replace the Reaper policy declaration.
