# SAM — Safe Auto-Merge

**Polyglot policy and merge-queue control plane.**

SAM coordinates pull-request eligibility, speculative queue planning and repository-level auto-merge. One policy contract is mirrored across C#, TypeScript, Go, Rust, Kotlin, Swift, PHP, SQL, Bash, Lua, Zig, Haskell, Erlang and Reaper. Malbolge is kept as an esoteric-language sentinel artifact and is not used for production policy execution.

## Operating model

- **Reaper** is the canonical readable policy contract.
- **GitHub / Bash adapter** performs real repository queries and requests GitHub auto-merge through `gh`. It never calls an immediate merge command.
- **Language adapters** implement the same eligibility decision and are tested independently.
- **Go / Rust / TypeScript** host queue and affected-graph planning primitives.
- **SQL** stores repository targets and merge attempts with idempotency and audit constraints.
- **Malbolge** is archival / educational only; it is not loaded by the merge worker.

The languages are complementary implementation surfaces, not fifteen competing merge controllers. Only the GitHub adapter has network-side effects.

## Canonical merge gate

A PR can be queued only when all conditions hold:

1. The PR is open and not a draft.
2. The title follows the Conventional Commits form used by SAM.
3. Required CI checks are present and successful.
4. The required human approval count is met (default: one).
5. Review threads are resolved.
6. The PR explicitly opts into auto-merge.
7. No blocking label is present.
8. GitHub still accepts the request under repository rules and merge-queue policy.

The fleet adapter fails closed when review or check data is absent, pending, failed, cancelled, skipped, or otherwise ambiguous. It requests **auto-merge**; GitHub performs the final merge only after the repository's own requirements pass.

## Repository settings (verified)

The current `Ivan-VHS/SAM` repository settings already report:

| Setting | Current value |
|---|---|
| GitHub auto-merge | Enabled |
| Merge commit | Allowed |
| Squash merge | Allowed |
| Rebase merge | Allowed |
| Update branch | Allowed |
| `main` protected flag | `false` |
| Active repository ruleset | `SAM`, targeting all branches |
| Rules in that ruleset | None |
| Non-fast-forward restriction | Not configured |

Because `main` is not protected and the active ruleset contains no `non_fast_forward` rule, GitHub currently permits force-pushes. SAM's Reaper policy now expresses the same permission. No force-push is performed by this project or by the fleet auto-merge worker.

Force-push is a repository permission, not a merge strategy. It replaces branch history and should be used deliberately. Auto-merge does not require force-push and does not bypass checks or review.

## Language layout

| Language | Implementation surface | Verification |
|---|---|---|
| C# | Risk classification and merge gate | .NET 8 console contract tests |
| TypeScript | Gate decision and speculative queue plan | TypeScript compile + Node tests |
| Go | Queue gate and batch bisection | `go test` |
| Rust | Gate decision and reverse dependency graph | `cargo test` |
| Kotlin | PR lifecycle state machine and gate | Kotlin/JVM contract runner |
| Swift | Ruleset / queue policy evaluator | `swiftc` contract runner |
| PHP | Webhook eligibility arbiter | PHP CLI contract test |
| SQL | PostgreSQL target and merge-attempt schema | PostgreSQL schema smoke test |
| Bash | GitHub CLI fleet auto-merge adapter | Shell syntax and dry-run tests |
| Lua | Bounded token-bucket rate limiter | Lua unit test |
| Zig | Fixed-capacity speculative slot scheduler | `zig test` |
| Haskell | Pure queue-gate predicate | GHC contract runner |
| Erlang | Isolated merge-slot worker | `erlc` + EUnit |
| Malbolge | Sentinel source artifact | Static encoding check; never executed by CI |
| Reaper | Canonical policy contract | Reaper reference CLI `--check` |

## Quick start

Run the toolchains available on the current machine:

```sh
make test-go
make test-rust
make test-ts
make test-csharp
make test-php
make test-sql
make test-bash
make test-lua
make test-zig
make test-haskell
make test-erlang
make test-swift
make test-kotlin
```

Run a dry-run against the configured repository fleet (requires `gh`, `jq`, and authenticated GitHub access):

```sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
```

Run Reaper policy validation after installing the Reaper package:

```sh
python -m reaper --check policy/merge_queue_policy.rpr
```

## Configuration

- `.github/federation-repos.json` is the explicit allow-list of repositories SAM may inspect.
- `policy/merge_queue_policy.rpr` defines the canonical queue and force-push policy.
- `contracts/merge_gate.v1.json` contains the cross-language policy constants and shared cases.
- `sql/merge_queue_schema.sql` stores target state and idempotent merge-attempt receipts.

SAM does not accept repository names, merge methods or branch targets from untrusted PR text. External actions require an explicit configured repository and successful policy evaluation.

## Safety boundaries

- The fleet script never uses `gh pr merge` without `--auto`.
- It never adds bypass labels or disables repository rules.
- It does not force-push, delete branches, rewrite tags, or change branch protection.
- It requires a human approval and a non-empty successful check set before requesting auto-merge.
- A missing credential, malformed config, API failure, missing check suite, or ambiguous state is a hard failure / skip, not permission.
- Malbolge is not executed by CI; it is an isolated source artifact.
