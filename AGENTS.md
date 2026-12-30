# SAM repository engineering agreement
> **Shared engineering baseline:** Read [SYSTEM_CONTEXT.prompt](SYSTEM_CONTEXT.prompt) and [IVAN_VHS_STYLE_MANIFESTO.md](IVAN_VHS_STYLE_MANIFESTO.md) alongside this file. This file contains repository-specific rules; the shared context supplies the portfolio-wide workflow and ownership contracts. Preserve this repository's product role, local safety boundaries and authoritative APIs. Where a shared preference conflicts with a local safety, architecture, licensing or compatibility contract, the local contract takes precedence.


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
