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

## Standard-to-implementation closure (mandatory)

Apply the [Continuity Doctrine v1](docs/CONTINUITY_DOCTRINE_V1.md) and maintain the [Continuity Evidence Ledger](docs/CONTINUITY_EVIDENCE_LEDGER_V1.json). All controls **C001–C100** are mandatory within this repository's own product, platform and ownership boundaries.

For every control, connect the normative requirement to:
- the real, domain-owned implementation or an executable guard proving the surface is intentionally absent;
- positive, negative, boundary and failure-path tests appropriate to that control;
- the exact command and CI workflow that execute those checks;
- the latest verified revision and concrete remaining work.

Candidate file paths, documentation, manifests, screenshots and unexecuted commands are not implementation evidence. Keep a control `planned` or `blocked` until its executable path exists. Use `partial` only for a real bounded implementation with an assigned check and explicit limitation. Use `implemented` only when the implementation and its verification have actually passed for the recorded scope.

The continuity audit validates ledger structure and evidence references; its passing result does **not** certify all 100 controls. Do not promote statuses to make the report look complete.

Run locally:

```sh
node --check tools/validate_continuity_doctrine.mjs
node tools/validate_continuity_doctrine.mjs --self-test
node tools/validate_continuity_doctrine.mjs
```



## Reaper-mandated execution authority v1 (mandatory)

- Reaper is the only admission, policy and dispatch authority for executable foreign-language layers in this repository. Do not directly launch a foreign interpreter, shell, language CLI, plugin or child program outside a verified Reaper dispatch path.
- Foreign-language execution is default-deny. Enable an adapter only after a Reaper dispatcher, bounded frontend, semantic bridge, typed-IR verifier, backend, source maps, differential conformance, explicit capability, operator approval and resource limits are all present and tested.
- The universal foreign dispatcher is not qualified. Keep foreign execution blocked; never use a raw interpreter or shell as a fallback. A catalogue entry, .rpr wrapper or parser check is not execution evidence.
- Reaper owns application/domain policy and orchestration. Preserve this repository's declared native boundary (C#/.NET contract host and authenticated GitHub transport); native code is allowed only behind a versioned ABI, reviewed adapter and Reaper admission. Do not rewrite qualified native mechanisms merely for language uniformity.
- Preserve JSON/YAML/Markdown/HTML/CSS/SQL/Dockerfile and other interchange artifacts as data or target descriptors. Reaper owns applicable validation, query contracts, generation and orchestration, not destructive extension renaming.
- Keep legacy sources until positive, negative, malformed-input, boundary and differential parity evidence passes. See [Reaper-mandated execution authority](docs/REAPER_MANDATORY_EXECUTION_V1.md) and its executable policy/tests.
