# MEMENTO repository engineering agreement

MEMENTO is a local-first attention workspace. RIFT is its first functional slice and owns the typed sticker contract, lifecycle, deterministic notification projections, Capsule persistence, Undo behavior, local outbox model and MORA layout policy.

## Domain rules

- Keep notification projections pure and derive them from explicit inputs, including `now_ms`. Do not add hidden wall-clock reads, background polling or implicit push side effects.
- Keep domain state separate from UI visibility and transient presentation state.
- Preserve complete before/after snapshots and relevant relationships for every operation advertised as undoable.
- Keep persistence local-first. A local outbox model is not peer discovery, transport, mesh handshake or successful remote delivery.
- Preserve the current Reaper syntax/runtime boundary. A partial native compiler path is an eligibility probe, not a production guarantee.

## State, persistence and recovery

- Define valid lifecycle transitions, error results and idempotency behavior for every sticker mutation.
- Capsule save/restore must define versioning, ownership, failure atomicity and behavior for malformed or interrupted state.
- Test save/restore equivalence, recovery after interruption, stale or duplicate outbox deltas, cancellation and retry behavior.
- Keep responsive layout changes from mutating domain state; honor keyboard, pointer, touch and accessibility behavior without hidden state loss.

## Engineering and verification

- Add positive, negative, malformed-input, boundary and deterministic replay tests for changed contracts.
- Preserve serialized data and IDs; use versioned migration and compatibility fixtures for format changes.
- State exactly which runtime, storage adapter and transport pieces are implemented, partial or planned.
- Keep changes focused and reviewable; no generic framework or hardware/OS feature is added without an owned product requirement.

## AutoForge ecosystem hardening

Use the [VHS AutoForge Ecosystem Hardening Standard](https://github.com/Ivan-VHS/Reaper/blob/main/docs/AUTOFORGE_ECOSYSTEM_HARDENING_V1.md) as the cross-repository adoption map. Apply the MEMENTO section only. Treat its criteria as acceptance gates, not feature claims.


## Every user message is a repository implementation task (mandatory)

Treat every incoming user message that expresses a requirement, correction, defect, feature, product decision, UX direction, or engineering feedback as work to be reflected in the relevant authoritative repository during the same task. Do not stop at acknowledgement, analysis, architecture commentary, a roadmap, or a proposed patch in chat.

- Convert feature requests into executable source and regression tests.
- Convert bug reports into reproduction, a regression test, a root-cause fix, and verification.
- Convert architecture and product decisions into enforceable contracts, implementation, and tests.
- Convert explanation/status requests into repository-side diagnostics, queries, validation or reporting code where a useful executable result is warranted.
- Keep documentation/configuration/CI tasks grounded in working scripts, schemas, tests or workflows. Never add decorative stubs merely to force a code change.
- Select the repository and module from the request and this repository's ownership boundaries. Preserve public APIs, ABI, formats, licenses, compatibility and product safety.
- Inspect before editing. Make focused, reviewable changes. Never overwrite unrelated work.
- Run the relevant checks; state exact changed files, commits/PRs, commands and real results. Never invent verification.
- If permissions, missing source or a genuine blocker prevents a repository change, provide the most useful grounded executable artifact and state the blocker explicitly. A chat-only acknowledgement is not task completion.

## Ivan-VHS portfolio identity (mandatory)

Use **Ivan-VHS** as the exact visible parent-brand wordmark on first-party repository surfaces. Use the repository's `assets/ivan-vhs-brand.svg` lockup in authored public-facing portfolio surfaces and preserve the shared near-black `#090A0C`, signal-yellow `#FFD400`, warm-white `#F5F2E9`, and muted-grey `#A6A6A6` palette where the parent signature is shown.

- Keep this product's own name, visual symbol, audience, license, scope and maturity claims primary. Ivan-VHS is the portfolio/publisher endorsement, never a product rename.
- Use the exact spelling `Ivan-VHS` in authored UI, artwork, documentation and metadata intended for people.
- Keep `Ivan-VHS` unchanged in GitHub owner names, repository URLs, clone URLs, source provenance and other machine identifiers that require the account namespace.
- Do not add third-party logos, vendor marks, promotional attribution banners, assistant/provider names, or external product branding as this project's identity. Provider interoperability, wire-format, SDK, dependency, model and service references may remain only where technically necessary and must be described neutrally and accurately.
- Do not alter third-party licenses, copyrights, upstream notices, trademarks, SDK ownership, provenance records, or copied/vendor assets.
- For visual changes, read the central [Ivan-VHS Portfolio Brand Standard v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_BRAND_STANDARD_V1.md), verify local asset references, and retain product-specific design tokens. The README must show the local parent lockup near the project heading and link to the standard.
