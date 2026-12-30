# SAM repository instructions

Read `AGENTS.md`, `policy/merge_queue_policy.rpr`, the canonical contract fixtures and `Makefile` before changing merge behavior. Apply `.github/instructions/language-harness.instructions.md` to every language surface.

## Product and ownership

- SAM is a polyglot policy and merge-queue control plane. Reaper is the single canonical readable policy; language adapters must remain behaviorally equivalent.
- The GitHub/Bash adapter is the only network-side-effect boundary. Request GitHub auto-merge; never substitute an immediate merge.
- Go/Rust/TypeScript planning primitives, SQL persistence, and language adapters are complementary roles, not independent competing controllers.
- Malbolge is archival/educational only and must never execute production policy.
- Preserve dry-run-first operation, least privilege, auditability, idempotency and explicit approval boundaries.

## Agent workflow

- Every policy change needs shared golden vectors and negative/boundary tests.
- Compare normalized outputs, stable reason codes and required-check interpretation across affected adapters.
- Exercise retries, cancellation, stale state, missing checks and permission failures.
- Run `make test-all` when practical; otherwise report each exact language test target not run.
- Do not merge a PR or authorize a merge based on one adapter's result.

## Shared Ivan-VHS / Infernal Systems context

Before reviewing or implementing changes, read the root [IVAN_VHS_STYLE_MANIFESTO.md](../IVAN_VHS_STYLE_MANIFESTO.md), [SYSTEM_CONTEXT.prompt](../SYSTEM_CONTEXT.prompt), AGENTS.md and CONTRIBUTING.md. Prefer integration over new subsystems; preserve local ownership, safety, ABI/API, license and resource contracts. Require explicit side effects, deterministic behavior where applicable, bounded inputs, real test evidence and synchronized documentation. Use idiomatic host-language style; the shared visual doctrine never overrides a repository's versioned design tokens. Do not include private identity or biometric data in commits. Do not make style-only review findings or weaken the existing approval/merge policy.
