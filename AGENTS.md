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

## Continuity doctrine (mandatory)

The [Continuity Doctrine v1](docs/CONTINUITY_DOCTRINE_V1.md) is normative for this repository. **C001–C100 are mandatory**: every control must be classified truthfully in the evidence ledger, with executable verification assigned before a control is claimed as partial or implemented. A planned control is not evidence of implementation; do not promote its status without a passing check and traceable evidence.


## Language and administration boundaries

- **Reaper** remains the canonical readable policy language. SAM uses the immutable upstream runtime pin declared in `sam/reaper.py`; do not describe the SAM adapter as a bundled or self-hosted Reaper compiler.
- **SAM Integration Language (SIL, `.sil`)** is declarative integration metadata only. It may not execute shell commands, interpolate environment variables, load arbitrary modules, or store credentials. Write declarations require idempotency and explicit confirmation.
- `contracts/managed_ops.v1.json` is a SAM-owned metadata registry. Retiring an entry changes that record and adds an audit event; it does not delete a workflow or change a live GitHub check.
- Local artifact cleanup may touch only regular files under `.sam-cache/`, `.sam-generated/` and `.sam-logs/`. Dry-run is the default; applying requires the exact `CLEAN-SAM` token.
- The isolated runtime at `.sam-runtime/reaper/` has its own separately confirmed uninstall operation. Never include it in generic cleanup.
- Never remove or rewrite GitHub branch protection, rulesets, required checks, approvals, external tools, source files or workflow definitions through local cleanup commands.
