# SAM — Identity Profile

## Product truth
SAM is a **policy-first merge control plane**. It evaluates pull-request evidence, plans safe queue progression and requests the repository host's auto-merge mechanism. It does not replace GitHub's merge engine or bypass required reviews, checks or repository rules.

## Visual identity: Gatehouse Queue
- **Metaphor:** a rail-and-gatehouse control yard: every pull request enters intake, passes explicit policy gates, joins a planned queue and is handed to GitHub for the final decision.
- **Palette:** Yard Green `#1D2823`; Signal Paper `#E5E2D1`; Gate Coral `#F06B4F`; Queue Lime `#A5C65D`; Switch Teal `#6DA6A0`.
- **Geometry:** parallel queue rails, switch junctions, gate bars, numbered tokens and audit-stamp shapes.
- **Typography:** industrial humanist sans for headings; monospaced labels for SHAs, branch names, reason codes and policy fields.
- **Graphic signature:** a queue token stopped at a policy gate, with a distinct handoff arrow to GitHub. Avoid merge-success imagery until the host result is verified.

## Verified product map
- **Operating path:** Observe → Evaluate → Explain → Queue → Request Auto-Merge → Verify Host Result.
- **Canonical gate conditions described by README:** PR open and not draft; required title format; required checks present and successful; human approval threshold; resolved review threads; explicit auto-merge opt-in; no blocking label; GitHub repository rules still accept the request.
- **Named surfaces:** `tools/samctl.py`, `cmd/mq-orchestrator/main.go`, `contracts/merge_gate.v1.json`.
- **Named adapters/utilities:** `scripts/fleet_automerge.sh`, `scripts/fast_merge_queue.sh`, `scripts/test_fleet_automerge.sh`; `lua/queue_rate_limiter.lua`.
- **Test files present:** `cmd/mq-orchestrator/main_test.go`, `memory_ledger_test.go`, `neuro_test.go`, `lua/queue_rate_limiter_test.lua`.
- **Repository areas present:** `cmd/`, `contracts/`, `policy/`, `src/`, `tools/`, `scripts/`, `sql/`, `lua/`, `neuro/`, `docs/`.
- **Workflow files present:** `merge-conveyor.yml`, `polyglot-contracts.yml`, `reusable-ecosystem-contract.yml`, `sam-ecosystem.yml`, `update-behind-pr-branches.yml`.

## Accuracy boundaries
- SAM requests GitHub auto-merge; the host performs the final merge only after repository requirements pass.
- The GitHub/Bash adapter is the only surface described as having network-side effects in the README.
- Workflow and test-file presence is inventory, not a passing result. No merge-success rate, queue throughput or coverage percentage is invented.

## Asset isolation
The rail-yard geometry, green/coral/lime palette and Gatehouse Queue visual language belong only to SAM. Do not reuse the queue tokens or gate icon elsewhere.

## Evidence reviewed
`README.md`, `ARCHITECTURE.md`, `CONTROL_CENTER.md`, repository tree on `main`, and the listed workflow/test paths. Default branch: `main`.
