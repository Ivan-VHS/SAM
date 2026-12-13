# SAM — Complete Product System

## Product boundary

**SAM** is a policy-first merge control plane. Its primary product surface is **Gatehouse**, with the current local Go command at `cmd/mq-orchestrator`. The checked-in command is a deterministic policy demonstration, not yet a production GitHub controller or full desktop application. SAM evaluates evidence, plans queue progression and requests the host's auto-merge mechanism; it never replaces or bypasses GitHub's merge engine.

## Canonical application stack

```text
Gatehouse — merge operations centre (CLI first; desktop dashboard only when implemented)
  ├─ PR Intake
  ├─ Merge Gate / reason inspector
  ├─ Queue Planner
  ├─ Change Graph
  ├─ Conformance Inspector
  └─ Decision Receipt Viewer
Application services — snapshots, eligibility, queue state and idempotency
Policy framework — versioned merge_gate contract and reason codes
Adapters — GitHub intake, checks, reviews, rulesets and auto-merge actuator
Planning modules — dependency ordering, conflict prediction and test impact
Persistence — leases, queue state, idempotency keys and receipts
Helper tools — contract validator, fixture runner, policy simulator and audit export
```

## Main application and helper tools

- **Gatehouse** is the canonical operator-facing workflow.
- **PR Intake** normalizes pull requests, branches, checks, reviews and repository rules.
- **Merge Gate** produces a deterministic eligibility decision with explicit reason codes.
- **Queue Planner** orders eligible work and records dependency assumptions.
- **Change Graph** links affected components and potential conflicts.
- **Conformance Inspector** runs shared test vectors against supported adapters.
- **Decision Receipt Viewer** explains the policy version, evidence, requested action and observed host result.
- The current Go command remains the local policy example until live provider adapters and state persistence are implemented and tested.

## Safety and state model

Eligibility is a pure function of a captured snapshot and a policy version. Missing, stale or ambiguous check/review data fails closed. Queue state uses leases and idempotency keys. The GitHub actuator may request auto-merge only; it must never issue an immediate merge command or weaken required reviews, checks or branch protections. A request is not a merge: SAM must observe and record the host's final result.

## Visual and interaction system

Use `design-system/` tokens and the Ivan-VHS black / white / yellow identity for any dashboard or desktop surface. Always expose source timestamp, freshness, required checks, approvals, unresolved threads, blocking labels and the exact reason for a decision. Use clear queued / blocked / requested / merged / failed / stale states with text labels. Never let color alone determine whether an operation is permitted.

## Frameworks and ownership

Keep one normative policy contract and one production control path. Other language implementations are adapters or conformance fixtures, not competing production controllers. Provider adapters own API normalization; the policy engine owns eligibility; the actuator is the only side-effect boundary; receipt storage owns immutable decision evidence. No runtime dependency on the entire Reaper toolchain is required for a basic merge decision.

## Completion gates

A production controller requires authenticated provider adapters, freshness checks, persistent idempotent queues, recovery behavior, audit receipts, permission tests, rate-limit handling and end-to-end tests against a controlled repository. Until then, label the implementation as a local policy prototype. Never claim auto-merge was requested or completed without an observed host response.
