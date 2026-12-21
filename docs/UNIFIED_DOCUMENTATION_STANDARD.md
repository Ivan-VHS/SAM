# Unified Documentation and Semantics Standard

**Canonical specification:** [Ivan-VHS Unified Documentation and Semantics Standard v1.2](https://github.com/Ivan-VHS/DAK/blob/main/docs/UNIFIED_DOCUMENTATION_STANDARD.md).

This page applies the shared documentation vocabulary and consolidation rules to SAM. It does not replace SAM's canonical merge-gate contract or polyglot conformance tests.

## SAM application

- **Canonical policy:** contracts/merge_gate.v1.json defines the versioned machine-readable requirements; policy/merge_queue_policy.rpr is the canonical human-readable Reaper policy contract. Language modules implement that decision and are not competing policy sources.
- **Compression:** remove repeated descriptions but preserve every gate condition, default, fail-closed case, status mapping, idempotency rule, error path, audit field and side-effect boundary.
- **Monolithization:** keep policy, decision schema, language adapters, queue-planning primitives, SQL persistence, GitHub adapter and operator workflow as bounded linked modules. Do not combine them into one generic merge controller.
- **Unification:** use one vocabulary for PR eligibility, approval, resolved threads, required checks, blocking labels, auto-merge intent, queue admission and verification. Conformance fixtures must demonstrate the same intended decision across supported adapters.

Only scripts/fleet_automerge.sh performs remote GitHub auto-merge requests. A request for auto-merge is not an immediate merge; GitHub repository rules and checks remain the final gate. See [Documentation Control](DOCUMENTATION_CONTROL.md) and [Polyglot Architecture](POLYGLOT_ARCHITECTURE.md).
