# Reaper integration boundary v1 — SAM

**Relationship:** `policy_conformance` · **Maturity:** `ci_conformance`  
**Machine-readable profile:** `.architecture/reaper-integration-profile.v1.json`  
**Portfolio registry:** [Reaper ecosystem registry](https://github.com/Ivan-VHS/Reaper/blob/main/.architecture/ecosystem-repository-registry.v1.json)  
**Shared code baseline:** [Ivan-VHS Code Style v1.1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_CODE_STYLE.md)

## Ownership

Reaper owns the canonical readable merge-policy source and language semantics. SAM owns PR eligibility, queue planning, idempotency, decision receipts, host-result reconciliation and the single GitHub auto-merge actuator. `contracts/merge_gate.v1.json` is the versioned machine-readable execution contract. Other language implementations are conformance adapters or fixtures, not competing production controllers.

## Runtime status

SAM installs and invokes the pinned Reaper reference runtime in CI to check and execute Reaper policy/conformance fixtures. This is a CI conformance dependency, not a requirement that every production merge worker embeds the entire Reaper toolchain.

## Safety and code rules

Follow the shared [Ivan-VHS Code Style](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_CODE_STYLE.md), local architecture and merge-gate contract. Unknown, missing or stale review/check evidence fails closed. SAM may request auto-merge only; GitHub remains responsible for the actual merge and its repository rules. Every actuator request is idempotent and produces an auditable receipt.


## Declarative integration surface

SAM also ships the **SAM Integration Language (SIL) v1** for integration metadata, separate from Reaper policy semantics. SIL compiles deterministic, contract-hashed JSON and does not execute commands. Reaper remains the sole readable policy authority; SIL describes only adapter boundaries.
