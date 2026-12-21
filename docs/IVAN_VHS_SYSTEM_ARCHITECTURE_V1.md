# SAM — Ivan-VHS repository architecture profile

**Portfolio:** Ivan-VHS  
**Product:** SAM  
**Primary domain:** pull-request eligibility, queue planning and host auto-merge requests  
**Architecture mode:** control_plane  
**Local centre:** Gatehouse / Merge Gate

This profile adapts the [Ivan-VHS System Architecture v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_SYSTEM_ARCHITECTURE_V1.md) to this repository. It is an ownership and path map, not a completion claim. The machine-readable record is [.vhs/repository-architecture.v1.json](../.vhs/repository-architecture.v1.json). Naming follows the [Ivan-VHS Naming Standard v1](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_NAMING_STANDARD_V1.md).

## Local centre

Evaluate repository evidence, produce deterministic eligibility decisions, plan queues and request host auto-merge.

This repository remains authoritative for its domain. Peer contributions are reviewed and adapted; they do not create hidden runtime dependencies or transfer domain ownership.

## Layer map

| Layer | Fit / state | Existing path anchors | Responsibility |
|---|---|---|---|
| foundation | native / mapped | src/, cmd/ | Deterministic policy primitives, reason codes and bounded queue values. |
| contracts | native / mapped | contracts/, policy/ | Merge gate policy, receipt and adapter conformance contracts. |
| systems | native / mapped | src/, neuro/ | Evidence intake, gate evaluation and queue planning. |
| frameworks | adapted / mapped | contracts/, src/ | Adapter conformance and queue orchestration. |
| subroutines | native / mapped | cmd/, lua/, sql/ | Snapshots, queue ordering, idempotency and audit operations. |
| applications | adapted / mapped | cmd/ | CLI and control-plane surface. |
| tools | native / mapped | tools/, scripts/ | Dry-run, diagnostics, adapter tests and release tools. |
| design | adapted / mapped | design-system/ | Merge decision, status and operator feedback. |
| coordination | native / mapped | policy/, contracts/ | Queue state, leases and host reconciliation. |
| flagship | adapted / mapped | cmd/ | Gatehouse CLI and queue workflow composition. |
| delivery | native / mapped | Makefile, .github/ | Language conformance, dry-run and release workflow. |

**Mapping semantics:** “mapped” means the listed path anchor exists in the repository tree. It does not certify implementation completeness, coverage or runtime behavior. “planned” and “not applicable” are deliberate decisions. No placeholder folders are created merely to imitate another repository.

## Peer contribution routes

- **Reaper — incoming, candidate:** Canonical policy contract and typed workflow semantics.
- **Pytyliki — incoming, candidate:** Optional bounded graph/queue primitives after correctness and performance tests.
- **OPlague — incoming, candidate:** Release/package evidence references.
- **VentuSample — incoming, candidate:** Build and deterministic render artifact receipts.
- **DAK — incoming, candidate:** Build, ABI and QEMU verification evidence.
- **Kaskad — incoming, candidate:** Reproducible publication/build evidence patterns.
- **Ynifed — outgoing, candidate:** Merge decisions, alternatives and host outcomes as audit records.
- **MEMENTO — outgoing, candidate:** Follow-up reminders linked to canonical PR/merge state.
- **Kungen — incoming, candidate:** Documentation-release review patterns.

Every transfer requires source/owner inspection, provenance and license review, compatibility analysis, adaptation, tests and a recorded ownership decision. Existing federations and language boundaries remain authoritative until explicitly versioned.

## Local guardrails

- SAM requests auto-merge; the host performs the actual merge.
- Missing, stale or ambiguous reviews/checks fail closed.
- Never bypass required protections or issue an immediate merge command.
- An accepted request is not a completed merge.

## Next implementation gate

1. Audit mapped paths against source, tests, workflows and current feature evidence.
2. Select one end-to-end domain vertical slice and make its canonical service/record the source of truth.
3. Validate contracts and dependency direction in CI.
4. Connect applications and tools to canonical services without duplicating domain behavior.
5. Accept peer contributions individually with provenance and conformance evidence.

“100%” is reserved for acceptance criteria verified against implementation, tests, build, packaging and supported-environment evidence.
