# Documentation Control — SAM

**Scope:** merge-gate policy, versioned contracts, polyglot adapters, queue planning, persistence, GitHub side effects, repository records, operational ledgers, access controls, operator instructions and release evidence.

## Source-of-truth hierarchy

1. contracts/merge_gate.v1.json — versioned machine-readable requirements.
2. policy/merge_queue_policy.rpr — canonical human-readable policy contract.
3. Adapter implementations and conformance tests — actual language-specific behavior and tested parity.
4. scripts/fleet_automerge.sh — sole network-side-effect path for remote auto-merge requests.
5. docs, README and diagrams — explanatory material; they must agree with the items above.\n6. docs/REPOSITORY_OFFICE_FINANCE_OPERATIONS_2027.md — operating procedures for records, resource accounting, role separation and audit; it does not override the sources above.

A language adapter does not become a second normative policy. If an adapter differs from the canonical contract, record it as a conformance defect and correct it rather than documenting the divergence as a new rule.

## Non-compressible rules

| Area | Preserve |
|---|---|
| Eligibility | Open/non-draft state, title policy, required CI, human approvals, resolved threads, blocking labels and explicit auto-merge intent |
| Fail-closed | Missing, pending, failed, cancelled, skipped or ambiguous evidence rejects queue admission |
| Side effects | Only the GitHub CLI fleet adapter requests remote auto-merge; no immediate merge action |
| Queue planning | Speculative plans and dependency graphs are advisory/local until an explicitly defined action |
| SQL | Schema versions, idempotency, receipt identity, transaction boundaries and audit history |
| Language adapters | Language-specific constraints, supported toolchain and exact conformance fixture |
| Permissions | Auto-merge, merge methods, branch protection and force-push permission are separate settings |
| Evidence | CI result, revision, environment, skipped/blocked toolchains and dry-run state are reported accurately |\n| Operational records | Change attempts reconcile by repository, PR and exact head SHA; missing evidence fails closed |\n| Resource accounting | Usage/cost values come from measured sources; forecasts and estimates are never presented as actuals |\n| Separation of duties | A change author cannot satisfy independent approval; AI output cannot approve or authorize itself |\n| Privacy | Secrets and personal HR/KYC/medical/financial records stay out of ordinary repository history |

## Consolidation rules

- Keep the merge-gate decision in one canonical contract and keep the human-readable Reaper declaration synchronized with it.
- Keep language adapters organized by implementation surface; do not create separate competing policies.
- Merge duplicate explanations into this control page or the canonical architecture page; link from language-specific guides.
- Record a new gate or field in the versioned contract before adding it to adapters.
- Update contract, adapters, fixtures, documentation index, root README and operator guidance in one reviewable change.
- Do not remove legacy language implementations until a replacement passes equivalent conformance checks and preserves IDs, persistence and audit behavior.

## Publication checklist

- [ ] Every gate condition maps to the JSON contract and Reaper declaration.
- [ ] Adapter claims link to implementation and conformance tests.
- [ ] Dry-run and network-side-effect modes are unmistakably distinguished.
- [ ] Auto-merge request is not described as an immediate merge or bypass.
- [ ] Toolchain availability is reported as passed, failed, blocked, skipped or not applicable accurately.
- [ ] Force-push policy is kept separate from merge strategy and auto-merge configuration.
- [ ] Documentation index, root README and cross-links resolve.
- [ ] No new policy claim is based only on an architecture diagram or roadmap.

## Related documents

- [Unified Documentation and Semantics Standard](UNIFIED_DOCUMENTATION_STANDARD.md)
- [Polyglot Architecture](POLYGLOT_ARCHITECTURE.md)
- [Reaper policy contract](../policy/merge_queue_policy.rpr)
- [Machine-readable merge gate](../contracts/merge_gate.v1.json)
