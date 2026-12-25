# SAM Capability Forge 6448

## Purpose

The Capability Forge adds a Reaper-native work-action catalog to SAM. It gives the control plane a single, versioned index for operational inspection, policy explanation, queue planning, CI evidence, security review, analytics and recovery workflows.

Source of truth: `dashboard/capability_forge_6448.rpr`.

## Exact catalog composition

The v1 catalog contains exactly **6,448** addressable action descriptors:

- **64 domains** across intake, policy, queue, CI, security, GitHub integration, analytics and operations.
- **10 operation families** per domain: inspect, validate, compare, explain, summarize, score, trace, report, plan and simulate.
- **10 perspectives** per operation: current state, history, freshness, ownership, risk, dependencies, policy, impact, capacity and anomalies.
- **48 cross-domain workflows** for practical end-to-end work.

The count is deterministic:

`64 × 10 × 10 + 48 = 6,448`.

The 6,400 generated domain actions are task descriptors produced from the three versioned catalogs. They are not represented as 6,400 independent network integrations. A shared Reaper dispatcher validates the action ID, scope and exact required capability, then classifies the intent as read-only, plan-only or request-only.

## Runtime surface

The module exports:

- `domain_catalog()`, `operation_catalog()`, `perspective_catalog()` and `core_workflow_catalog()`.
- `capability_catalog()` for a full catalog export.
- `capability_page(page, page_size)` for bounded pagination (1–100 records).
- `actions_for_domain(domain_id)`, `domain_action_count(domain_id)` and `action_lookup(id)`.
- `capability_catalog_valid()`, `catalog_summary()` and `capability_manifest()`.
- `capability_action_decision(...)` and `prepare_capability_action(...)`.
- `automerge_request_decision(...)` for the single request-only operation.

IDs are numeric, stable and append-only within v1. Do not reorder the source domain, operation, perspective or workflow catalogs. Extend a future version by appending records and increasing the schema/version deliberately.

## Dispatch and safety

The default mode is read-only. Read operations return a read-query decision; plan and simulate operations return a host-review proposal. A prepared envelope records `effect = none` and `completed = false`: the Reaper module does not pretend that a host adapter has executed the task.

Exactly one action, ID `6448`, may proceed to the auto-merge request gate. It requires:

1. The `sam_queue_dashboard` scope.
2. The exact `sam.automerge.request` capability.
3. Explicit confirmation.
4. A repository allow-list result of `true`.
5. A valid idempotency key.
6. A PR record that passes the canonical `policy/reaper_merge_application.rpr` eligibility function.

Even then, the module returns only `eligible-to-request-github-automerge`. The existing GitHub actuator remains the only provider-side request path. GitHub performs the final merge and enforces branch protection, approvals and required checks.

Immediate merge, force-push, check/review bypass, protected-branch deletion and secret-value access remain forbidden. Security inspection is metadata-only.

## Application integration

The SAM control shell now exposes a `capabilities` page with `sam.capabilities.read`. The Reaper-native product UI profile publishes the same route. The page supports listing, searching and inspecting catalog entries; it does not grant new host permissions.

## Verification

Run:

```sh
make test-reaper
```

The dedicated Reaper contract test checks the exact catalog count, generated ID boundaries, 100 actions per domain, page bounds, exact capability matching, denied authority, the single auto-merge request gate and fail-closed review/check cases.
