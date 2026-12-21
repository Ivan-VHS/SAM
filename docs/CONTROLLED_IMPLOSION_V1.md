# Controlled Implosion Standard v1

**Status:** policy-governance and merge-queue architecture method; this document does not request merges, alter rulesets or change auto-merge settings.

## 1. Meaning and scope

Implosion has a physical meaning (inward collapse), a specialized phonetic meaning and a figurative organizational-failure meaning. SAM defines **controlled policy implosion** as converging multiple policy copies into one canonical, inspectable merge-gate contract while keeping language adapters, queue planning and the remote GitHub side-effect boundary separately testable.

It is policy convergence, not permission expansion.

## 2. Canonical authority model

`Reaper policy → versioned merge-gate contract → language adapters + conformance vectors → fail-closed queue planner → explicit GitHub auto-merge request`

The adapters are implementations and compatibility checks, not competing policy authorities. The GitHub adapter remains the only network-side-effect path. GitHub's own branch protection, rulesets, review and check requirements remain final.

## 3. Invariants

1. Missing, pending, failed, cancelled, skipped or ambiguous checks fail closed.
2. Human approval and resolved review requirements remain explicit.
3. The fleet allow-list is the sole repository-target authority.
4. Untrusted PR text cannot select repositories, branches, merge methods or privileged actions.
5. SAM requests auto-merge only; it does not bypass checks, add bypass labels, rewrite history or perform immediate merges.
6. No cleanup may silently change force-push or branch-protection semantics.
7. Cross-language adapters must agree with the canonical contract on the shared test vectors.

## 4. Application procedure

1. Enumerate every copy of merge policy, constants, defaults and adapter-specific exceptions.
2. Identify the canonical Reaper policy and versioned JSON contract.
3. Generate or curate shared positive, negative, malformed and boundary fixtures from the canonical decision table.
4. Keep adapters thin: parse their inputs, call their local policy implementation, and emit a structured result.
5. Keep queue scheduling and speculative planning separate from authorization.
6. Keep the GitHub request adapter separate from evaluation and require explicit opt-in.
7. Retire a duplicate policy rule only after every active adapter passes the same fixtures and rollback is documented.

## 5. Acceptance evidence

Require cross-language conformance, fail-closed tests for absent data, idempotent audit records, dry-run coverage, allow-list enforcement and evidence that the GitHub adapter uses only the authorized auto-merge route. The repository's ruleset and branch settings are external runtime state and must be checked live; the existence of this document does not attest to their current state.

Track rule duplication, adapter drift, ambiguous state handling and queue wait/refresh behavior. Do not optimize merge throughput by weakening approval, CI or branch policy.

## 6. Stop conditions

Stop if policy copies disagree, missing data becomes permissive, a language adapter gains network authority, a target can be selected from untrusted content, or any proposed simplification bypasses GitHub's final controls.

## 7. Terminology note

“Controlled policy implosion” is SAM's local method for reducing policy drift. It is not a merge strategy and does not itself authorize merges.

## Sources

- [Bozeman, “Toward a Theory of Organizational Implosion”](https://doi.org/10.1177/0275074010381781).
- [Institutional implosion and internal policy action](https://onlinelibrary.wiley.com/doi/10.1111/spol.12998).
- [Académie française: implosion](https://www.dictionnaire-academie.fr/article/A9I0413).
