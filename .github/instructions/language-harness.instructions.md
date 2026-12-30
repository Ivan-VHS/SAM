---
applyTo: "**/*.rpr,**/*.sil,**/*.py,**/*.go,**/*.c,**/*.h,**/*.rs,**/*.ts,**/*.tsx,**/*.js,**/*.mjs,**/*.cs,**/*.kt,**/*.kts,**/*.swift,**/*.php,**/*.sql,**/*.sh,**/*.lua,**/*.hs,**/*.erl,**/*.zig"
---

# SAM — polyglot policy and agent-evaluation harness

Read `AGENTS.md`, `.github/copilot-instructions.md`, the canonical Reaper policy, versioned schemas and `Makefile` before changing an adapter.

## Canonical policy

- **Reaper (`.rpr`) is the single readable policy authority.** Language implementations are independent adapters, not competing policy engines.
- Keep eligibility decisions, required-check semantics, actor trust, branch protection, merge-queue behavior and audit records identical across implementations.
- Only the explicitly documented GitHub adapter may perform network-side effects. Request auto-merge; never replace it with an immediate merge.
- Adapter outputs must preserve stable reason codes and machine-readable fields. Every new policy case must have shared golden fixtures and negative cases.

## Language-specific guardrails

- **Python:** deterministic CLI, typed boundary parsing and idempotent dry-run behavior.
- **Go:** queue coordinator; use context cancellation, bounded concurrency, race tests and explicit retry/idempotency semantics.
- **Rust:** affected dependency graph and native queue primitives; preserve ownership and test under sanitizers where supported.
- **TypeScript/JavaScript:** planner and adapters; strict runtime validation at JSON/network boundaries, no implicit coercion or unhandled promise paths.
- **C:** bounded native primitives; check overflow, lock ordering, allocation failure and data races.
- **C#:** policy adapter; preserve enum/reason-code parity and nullable/serialization contracts.
- **Kotlin:** PR state machine; keep transitions explicit and exhaustive.
- **Swift:** pure policy evaluation where implemented; do not introduce hidden network effects.
- **PHP:** webhook arbiter; authenticate input, validate signatures/replay windows and escape output.
- **SQL:** schema and constraints are authoritative for persisted invariants; create migrations and rollback tests, use disposable databases only.
- **Bash:** operational adapter only; quote every expansion, avoid `eval`, fail closed and make dry-run the default.
- **Lua:** bounded support logic; preserve deterministic behavior and test edge cases.
- **Haskell:** pure reference logic; retain explicit types and property-oriented tests.
- **Erlang:** isolated worker/state machine; preserve supervision, message bounds and idempotent handling.
- **Zig:** low-level ring/slot primitives; check integer overflow, alignment and allocator ownership.
- **Reaper:** canonical specification and readable policy. Malbolge is archival only and must not be used in production policy.

## Eval-driven parity gate

- For each behavior change, run the canonical Reaper policy fixtures and every adapter test for the affected languages.
- Compare normalized outputs against shared golden vectors: same result, stable reason code, same required-check interpretation.
- Include malformed, missing, duplicate, reordered and boundary inputs; inject retries, cancellation and stale state.
- Run `make test-all` when practical; otherwise list exact language targets run and explain what remains unverified.
- Do not call a PR eligible or execute a merge because one adapter passed. All required checks and repository policy must agree.

- **SAM Integration Language (SIL):** declarative metadata only; reject shell/command execution, dynamic imports, credential fields and interpolation. Keep contract paths inside the repository, hash referenced contracts and require idempotency plus explicit confirmation for every write boundary.
- **SAM administration:** a retired entry remains auditable metadata. Generated-file cleanup is confined to `.sam-cache/`, `.sam-generated/` and `.sam-logs/`; never alter GitHub branch protection, required checks, workflow files or `.sam-runtime/`.
