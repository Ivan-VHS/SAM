# Product System

## Product identity and main application

**SAM** is a policy-first merge control plane. Its operator-facing product is **Gatehouse**; the existing Go command at `cmd/mq-orchestrator` is a deterministic policy prototype, not a production GitHub controller or a full desktop dashboard.

## Complete stack

```text
Gatehouse — merge operations centre (CLI first)
  ├─ PR Intake
  ├─ Merge Gate / reason inspector
  ├─ Queue Planner
  ├─ Change Graph
  ├─ Conformance Inspector
  └─ Decision Receipt Viewer
Application services — snapshots, eligibility, queue state and idempotency
Policy framework — versioned merge_gate contract and reason codes
Adapters — provider intake, checks, reviews, rulesets and auto-merge actuator
Planning — dependency ordering, conflict prediction and test impact
Persistence — leases, queue state, idempotency keys and receipts
Helper tools — contract validator, fixture runner, policy simulator and audit export
```

## Safety and visual system

Eligibility is a pure decision over a captured snapshot and policy version. Missing, stale or ambiguous evidence fails closed. SAM may request host auto-merge but must never issue immediate merge or weaken protection. A request is not a merge; the host result must be observed. Any dashboard uses Ivan-VHS black / white / yellow tokens and exposes source freshness, approvals, checks, blocks and reason codes.

## Completion gates

Production needs authenticated adapters, freshness checks, persistent idempotent queues, recovery, audit receipts, rate-limit handling and controlled end-to-end tests. Until then, label it as a local policy prototype.

## Application access and writable operations

Gatehouse is a **read/write operator application**. It MUST create and update PR intake snapshots, policy configuration, queue state, leases, idempotency records, merge intents and decision receipts through authenticated, audited adapters. A policy decision can be pure/read-only, but the application must persist operator-managed configuration and queue work. SAM may request auto-merge through the approved host adapter; it MUST NOT bypass GitHub rules, issue immediate merges or weaken protections. The action boundary is not an app-wide read-only restriction.

Normative access rule: [Universal Application Access Policy v1](https://github.com/Ivan-VHS/DAK/blob/main/docs/APPLICATION_ACCESS_POLICY_V1.md) applies to this product and every application across the Ivan-VHS ecosystem. Every application must have meaningful writable application-owned state; `read-only` is operation-level only.

## GitHub Studio — second operator surface

SAM keeps Gatehouse as its policy-first merge control plane and adds **GitHub Studio** as a separate repository operations surface. Studio covers authenticated repository discovery, tree browsing, guarded multi-file uploads, draft Release asset delivery, pull-request inventory, workflow-run inspection and a searchable 500-capability map.

This surface does not replace the single Gatehouse merge policy or add a competing merge actuator. It does not merge pull requests, modify branch protection, or bypass host rules. Its write operations are limited to repository content commits and draft Release creation / asset uploads after an explicit operator action. The browser client keeps the fine-grained token in memory only; a production multi-user deployment should replace manual token entry with a reviewed GitHub App authorization flow and a trusted backend.
