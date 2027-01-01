# ALL-REPOSITORIES / ZERO-N/A
**Binding portfolio standard.** Canonical owner: [Reaper](https://github.com/Ivan-VHS/Reaper). Global registry and gate: [portfolio-work-order.json](https://github.com/Ivan-VHS/Reaper/blob/main/portfolio-work-order.json), [execution standard](https://github.com/Ivan-VHS/Reaper/blob/main/ALL_REPOSITORIES_EXECUTION_STANDARD.md).

Every user-assigned task must produce a substantive, role-specific contribution in **all 13 repositories** in the live Ivan-VHS registry. No repository may be omitted, silently skipped, marked "not applicable", or represented only by a mention in a plan.

Keep one authoritative owner for each capability. All other repositories still contribute through a concrete implementation, adapter, contract, integration, test, verification fixture, build/release tool, safety boundary, research evidence, documentation, curriculum/content artifact or recovery work that fits their real architecture. Do not copy the same product implementation everywhere, force an unsafe change, or fabricate a result.

For every task: reconcile all 13 repos with GitHub; create one task ID and a 13-row Reaper work order; create one distinct deliverable in every repo; update each local `.portfolio/task.json`; run local checks and the Reaper portfolio gate; keep the task open until all 13 contributions and both gates are verified.

Each local task record must contain `schema_version`, `task_id`, exact `repository`, substantive `contribution`, non-empty `deliverables`, verifiable `evidence`, and `status` (`implemented` or `verified`). Every listed deliverable must exist. Local GitHub Actions validate the record on pull requests and pushes. Reaper validates the complete portfolio matrix.

No task is complete while any row is missing, blocked, unsupported or unverified. If a requested product change conflicts with a local safety, architecture, licensing or capability boundary, create a safe artifact such as a denial test, compatibility contract, adapter, migration plan or reproducible impact evidence. Never invent an irrelevant product feature or fabricate results. A blocked row remains incomplete.

## Canonical 13-repository registry
- [Pytyliki](https://github.com/Ivan-VHS/Pytyliki)
- [Reaper](https://github.com/Ivan-VHS/Reaper)
- [OPlague](https://github.com/Ivan-VHS/OPlague)
- [VentuSample](https://github.com/Ivan-VHS/VentuSample)
- [DAK](https://github.com/Ivan-VHS/DAK)
- [Kaskad](https://github.com/Ivan-VHS/Kaskad)
- [SAM](https://github.com/Ivan-VHS/SAM)
- [Kungen](https://github.com/Ivan-VHS/Kungen)
- [Potreby](https://github.com/Ivan-VHS/Potreby)
- [DIND](https://github.com/Ivan-VHS/DIND)
- [Noi](https://github.com/Ivan-VHS/Noi)
- [Builder-UPT](https://github.com/Ivan-VHS/Builder-UPT)
- [HopeYouRise](https://github.com/Ivan-VHS/HopeYouRise)

## Local participation rule

Guarded GitHub delivery, pull-request policy, merge queues, audit records and repository orchestration.

Translate each portfolio task into guarded GitHub orchestration, policy evaluation, delivery receipts, PR/CI evidence or merge-safety checks; never bypass repository protections or mutate merge state without eligibility proof.
