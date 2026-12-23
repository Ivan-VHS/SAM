# Repository Compression and Integrity Standard

**Status:** Active rollout proposal — pending PR merge  
**Adoption date:** 2026-12-13  
**Applies to:** Tracked source, contracts, documentation, tests, build assets and release records in this repository.

## 1. Purpose

This repository applies the sequence **compression → unification → structural integrity → clarity**. Compression means removing duplicated authority and making relationships explicit; it does not mean deleting content to reduce file count. Simplification is achieved through integration, traceability and clear ownership.

SAM is the Safe Auto-Merge policy and merge-queue control plane. Reaper remains the readable canonical policy contract; the GitHub/Bash adapter performs repository queries and requests GitHub auto-merge through gh. Language adapters are independent implementations of the same eligibility decision.

## 2. Architectural invariants

1. Preserve existing domain boundaries and working directory structure. A directory is not renamed, moved or deleted merely to make the tree look uniform.
2. Keep one canonical definition for each public concept, schema, rule or data contract. Other locations reference it or declare a generated projection.
3. Reuse the repository's existing schemas, contracts, data, policy, research, language or equivalent domain home. A literal ontology directory is optional, not a migration requirement.
4. Add abstractions only when they remove demonstrated duplication or give a repeatedly used concept one clear owner. Do not create generic frameworks for hypothetical reuse.
5. Preserve public APIs, ABI, identifiers, serialized formats, file provenance, licenses and user-visible behavior unless a separately reviewed, versioned migration explicitly changes them.

## 3. Inventory and ownership record

Every tracked file must be classifiable during a full inventory by these fields:

| Field | Required meaning |
|---|---|
| path | Exact repository-relative path |
| owner | Responsible module or named maintainer; never infer from a folder name |
| purpose | One sentence describing the file's unique responsibility |
| state | active, generated, vendored, fixture, deprecated, or candidate-for-removal |
| canonical_source | Source-of-truth path, or self |
| depends_on | Important local interfaces, schemas, generators or consumers |
| validation | Test, workflow, schema or review that protects the file |
| migration | Required compatibility or deprecation action, or none |

An unknown owner or relationship is recorded as unknown and investigated; it is not guessed. Similar-looking files are only duplicate candidates until their semantics, references, history, generated status and consumers have been checked.

### Initial repository-tree baseline

- Recursive Git tree entries observed on the adoption date: **202** (directories and files; not a semantic owner inventory).
- Existing top-level domain areas: contracts/, policy/ — canonical merge eligibility and policy contracts; cmd/, src/ — adapters and queue/control-plane implementation; sql/ — durable queue and audit state; neuro/ — supporting planning and analysis; scripts/, lua/ — bounded adapters and tooling; docs/, tests/, .github/ — policy explanation, verification and automation.
- This baseline is a dated discovery snapshot, not a claim that every file has already received an owner or semantic review. Record subsequent file-level findings through focused inventory updates.

## 4. Language, identifiers and metadata

- Preserve established language, naming, file-extension and localization conventions.
- New names must be unique, searchable and consistent with the owning language or domain. Do not mass-rename for decoration.
- Normative rules use explicit actors, conditions, outcomes and controlled terms. Use MUST, SHOULD and MAY only where their obligations are defined.
- Explanatory prose may remain human-readable. Do not ban useful context, scientific nuance or historical evidence in the name of artificial brevity.
- Keep machine metadata valid against the repository's existing schema. Do not invent metadata fields without a consumer and validation path.

## 5. Canonical sources and generated projections

- A source document, schema, contract or model is authoritative only when its owner and role are explicit.
- Generate websites, PDFs, API descriptions, indexes, glossaries, changelogs or release artifacts only when a real generator and reproducible build path exist.
- Never hand-edit generated output as if it were source. Update the source and regenerate; if generation is not implemented, label the artifact as maintained manually rather than claiming synchronization.
- A derived translation is checked against its declared source language and freshness. No translation silently overrides the canonical source.
- Record provenance (version/tag and commit where practical) on published outputs.

## 6. Verification and CI

Use the repository's existing workflows and test entry points as the baseline. Each substantive change must identify affected contracts and consumers, add the narrowest relevant regression coverage, and run the available focused checks. Run broader checks when practical and report exact commands and outcomes. A workflow, linter or generator is not an enforced gate until it is present, enabled and observed running.

Preserve the canonical merge gate: open non-draft PR, Conventional Commit title where configured, successful required checks, required human approval and resolved review threads. The adapter must never invoke an immediate merge operation. Keep queue planning separate from external side effects and preserve idempotency and auditability.

Do not add a decorative workflow, placeholder validator, false-positive linter or new runtime dependency merely to make this standard appear automated. Encode a rule in tooling only when the check is deterministic, has a clear owner and can be tested against valid and invalid examples.

## 7. Changes, review and releases

- Keep commits atomic: one logical concern per commit. Follow the repository's configured commit convention; use Conventional Commits where the repository already enforces it.
- A pull request records what changed, why, affected interfaces/data, compatibility risk, validation performed and rollback/migration path.
- Run lint, tests and build checks before merge. Do not bypass branch rules or treat an unreviewed auto-merge request as approval.
- Use version tags and release conventions already implemented by this repository. Breaking contract changes require an explicit migration note and compatibility evidence.
- Preserve Git history. Never rewrite published history as a cleanup technique.

## 8. Safe compression procedure

1. Inventory paths and classify generated, vendored, fixture and source files.
2. Identify candidate duplication and map inbound references and downstream consumers.
3. Select one canonical source only after comparing meaning and provenance.
4. Migrate links and consumers in a reviewable change; keep compatibility shims when required.
5. Validate schemas, tests, builds, documentation links and release outputs.
6. Deprecate before removal. Delete only when references are proven absent and the removal is reviewed.
7. Record the decision and update the inventory.

**Completion criterion:** fewer competing definitions, stronger traceability, preserved behavior and reproducible verification—not a smaller file count by itself.

## 9. Modular-monolith target and acceptance gates

The target is **one cohesive product core per repository, composed from explicit domain modules**. This is a modular-monolith architecture at the product boundary—not one source file, not one giant namespace, not a forced single process or binary, and not a merger of separate repositories.

### Target topology

1. **One authoritative core graph.** This repository's `ARCHITECTURE.md` is the canonical map of the product core, its domain modules and its execution/data flow. Keep one owner for each public concept, policy, schema and state transition.
2. **Modules own behavior; surfaces adapt.** CLI, desktop, mobile, web, control-center, automation and packaging surfaces call the owning core module through an explicit local API or versioned contract. They must not grow separate implementations of core rules.
3. **One composition path per deliverable.** Each supported delivery target has one authoritative build and test path. The root build orchestrates the modules; target-specific toolchains and platform variants remain explicit rather than being hidden behind a fake universal build.
4. **Ports and adapters stay at the edges.** OS, hardware, filesystem, network, database, UI and third-party integrations are isolated behind narrow interfaces. Keep privilege, security, plugin, device, kernel/user-space and failure-isolation boundaries wherever the product requires them.
5. **Cross-repository capabilities have one owner.** Consume the owning repository's versioned contract or supported integration. Do not copy another repository's engine, policy or source-of-truth implementation into this repository.
6. **Generated surfaces are projections.** Documentation indexes, catalogs, UI metadata, language bindings and release artifacts must point back to their canonical source and have a reproducible generator before they are described as generated.

### Safe consolidation sequence

1. Inventory candidate duplicate modules and record their owners, callers, contracts, tests and provenance.
2. Compare semantics before choosing the canonical implementation; similar filenames or code shape are not proof of equivalence.
3. Move or consolidate behavior behind the canonical module API while preserving public identifiers, ABI, schemas, serialized data and observable behavior.
4. Convert secondary implementations into thin adapters or compatibility facades; add conformance tests against the canonical behavior.
5. Deprecate old paths with a migration note. Remove code only after references are proven absent and focused plus integration checks pass.

### Completion gates

- Every core module has one named responsibility and one canonical owner.
- Every public contract has one authoritative definition; other copies are generated projections, adapters or explicitly versioned compatibility surfaces.
- Product surfaces share core behavior instead of maintaining parallel business rules.
- Each delivery target has a reproducible build/test route, and CI exercises the relevant module and integration boundaries.
- Platform, security and process boundaries are preserved intentionally and documented.
- The change includes an ownership map, compatibility note, exact validation results and rollback/deprecation path.

**Monolithization is complete only when competing implementations and sources of truth have been removed or explicitly bounded—not when folders have merely been moved or renamed.**
