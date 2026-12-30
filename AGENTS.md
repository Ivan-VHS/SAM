# SAM repository engineering agreement

SAM is the policy-first merge control plane. It owns pull-request eligibility, queue planning, idempotency, decision receipts, host-result reconciliation and the single GitHub auto-merge actuator.

## Reaper relationship

Reaper is the canonical readable policy and language-semantics owner. SAM consumes Reaper policy through CI conformance. The versioned `contracts/merge_gate.v1.json` is the machine-readable execution contract; the production merge worker does not require an embedded Reaper runtime.

## Implementation boundaries

- Keep one normative merge policy and one production GitHub actuator. Other language implementations are conformance adapters or fixtures, not competing production controllers.
- Missing, stale or ambiguous reviews/checks fail closed.
- Request GitHub auto-merge only. Never perform an immediate merge or bypass host branch protection, approvals or required checks.
- Every external side effect needs an idempotency key and an auditable receipt.
- Keep CI permissions least-privilege and workflows bounded.

## Cross-repository code standard

Follow the [Reaper Ecosystem Repository Integration v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/ECOSYSTEM_REPOSITORY_INTEGRATION_V1.md) and [Ivan-VHS Code Style v1.1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_CODE_STYLE.md). Preserve each language's idioms, APIs, serialization and tests. Do not mass-format, mass-rename or add production language controllers solely for uniformity.


## Mandatory maximalist visual direction

For every user-facing visual change—application UI, desktop shell, web surface, illustrations, character art, diagrams, documentation visuals, screenshots and visual assets—follow [Maximalist Art Direction Standard](design-system/MAXIMALIST_ART_DIRECTION_V1.md). Maximalism is normative and overrides conflicting minimalist, flat-placeholder or schematic visual directions.

Do not substitute primitive vectors, stick figures, line-only silhouettes, flat planes or empty abstractions for complete human forms, spatial scenes, real materials and subject-specific imagery. Do not ship skeletal placeholder visuals as finished product work. Vector and SVG remain valid implementation formats when they deliver detailed, meaningful art or precise technical graphics; they must not be used to reduce expressive subjects to primitive geometry.

Preserve the product's identity, task hierarchy, engineering boundaries and native platform conventions. Maximalism means purposeful richness, not random clutter. Keep text readable, status truthful, controls functional, accessibility intact, motion respectful of user preferences, and performance/resource budgets bounded. Preserve APIs, ABIs, serialized formats, deterministic behavior, security boundaries and test contracts. A policy or documentation update alone does not count as a runtime visual migration; update source assets, generated adapters, regression checks and visual evidence together.
