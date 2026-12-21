# Reciprocal repository-language evolution — SAM

**Local profile:** `.vhs/reciprocal-evolution.v1.json`  
**Canonical rule:** [Reaper Reciprocal Repository-Language Evolution v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/RECIPROCAL_REPOSITORY_LANGUAGE_EVOLUTION_V1.md)

## Repository ownership

Merge mediation, queue policy, coordination and project-specific adapters. Reaper is the target for new general policy/orchestration; Pytyliki for new bounded native mechanisms.

## Two-way enrichment

**Repository → language**

- Merge lifecycle, branch-state invariants, risk evidence and queue scheduling enrich Reaper policy modules, typed state and diagnostics.
- Bounded scheduling, ring-buffer, concurrency and native resource constraints may enrich Pytyliki.

**Language → repository**

- Mature Reaper workflow contracts become native merge mediation and validation surfaces.
- Pytyliki supplies only bounded native mechanisms behind a versioned ABI; repository-specific adapters retain single ownership.

## Preservation boundaries

- Do not mechanically rewrite or merge existing Go, Rust, Zig, TypeScript, Erlang, Haskell, Swift, Kotlin, C# or other adapters.
- New product logic must use the owning Reaper or Pytyliki surface; legacy third-language sources remain only behind an explicit migration/parity boundary and are not a reason to add new logic.
- No automated merge or branch mutation without the repository's explicit policy, verified evidence and permission gate.

## Task rule

For every non-trivial task, inspect both directions before coding. Adapt useful invariants to the receiving language and architecture; never copy blindly or duplicate ownership. When a missing language feature blocks safe native implementation, evolve the owning language in the same task where feasible, add native positive/negative/boundary tests, then use the feature. Keep implementation maturity honest, effects explicit, peer calls versioned and security boundaries bounded. Record why a transfer is not applicable instead of creating decorative abstractions.

Each cross-boundary change records donor, receiver, direction, owner, adaptation, maturity before/after, source and test anchors, security/effect boundary and parity evidence. The Reaper 500,000-character production-source gate applies only to qualified Reaper `.rpr` code; it is not a padding target here.
