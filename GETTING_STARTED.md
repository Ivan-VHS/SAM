# SAM — Getting Started

A beginner's guide to the Safe Auto-Merge policy and its adapters.

## 1. What SAM does

SAM is a polyglot policy and merge-queue control plane. Reaper is the canonical readable policy contract. Language adapters implement the same eligibility decision; the GitHub/Bash adapter is the network-facing surface. SQL stores target and attempt records. The Malbolge file is educational/archive material and is not executed by the merge worker.

SAM requests GitHub **auto-merge**; GitHub performs the final merge only after repository rules and required checks pass.

## 2. Understand the merge gate

A pull request is eligible only when the documented gate is satisfied:

- It is open and not a draft.
- Its title follows the project's Conventional Commits form.
- Required checks are present and successful.
- The required human approval count is met.
- Review threads are resolved.
- The PR opted into auto-merge.
- No blocking label is present.
- GitHub accepts the request under repository rules.

The policy fails closed when checks or review data are missing, pending, failed, cancelled, skipped, or ambiguous.

## 3. Run available tests

Run whichever toolchains are installed on your machine:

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

The repository README lists the language-specific implementation surfaces and verification paths. A missing local toolchain is not a passing test; report skipped targets clearly.

Validate the canonical Reaper policy:

```sh
python -m reaper --check policy/merge_queue_policy.rpr
```

## 4. Start with a dry run

The fleet adapter requires GitHub CLI (`gh`), `jq`, authenticated GitHub access, and an explicit allow-list in `.github/federation-repos.json`.

Use dry-run mode first:

```sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
```

Inspect the output and configuration before considering any live request. Do not remove the dry-run guard while learning the workflow. The adapter requests auto-merge; it must not bypass reviews, disable branch rules, or force-push.

## 5. Understand configuration

- `.github/federation-repos.json`: explicit repository allow-list.
- `policy/merge_queue_policy.rpr`: canonical queue and force-push policy.
- `contracts/merge_gate.v1.json`: cross-language constants and shared cases.
- `sql/merge_queue_schema.sql`: target state and idempotent attempt records.

Never accept repository names, target branches, or merge methods from untrusted pull-request text.

## 6. Read next

Start with the root [README](README.md), [Neuro Integration Map](neuro/docs/NEURO_INTEGRATION_MAP.md), [Upstream Components](neuro/UPSTREAM_COMPONENTS.md), and the contribution instructions if present.

## First contribution checklist

Keep policy behavior identical across adapters, add shared contract cases, test failure/ambiguous states, and verify that every network-side effect stays behind the explicit GitHub adapter and repository allow-list.
