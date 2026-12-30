# SAM — Application Core & UI Reachability Map

## Product boundary

**One product:** SAM Gatehouse.  
**Canonical executable:** `cmd/mq-orchestrator`.  
**Native shell:** `sam_app.py` (Tk/ttk); CLI commands are a second adapter over the same application services.  
**Domain owner:** Go application services and the canonical merge-gate/policy contracts.

The current native desktop source contains an Operations view and a GitHub Fleet view. Its UI profile must describe this native Tk shell, not the superseded local browser fixture.

## Application kernel

The Gatehouse kernel owns configuration loading, snapshot normalization, policy evaluation, change/dependency graph, queue planning, command registration, GitHub actuator authorization, reconciliation and decision receipts. UI and CLI must call this same service graph.

## Module-to-UI map

| Module | Main UI destination | Required reachable actions |
|---|---|---|
| Intake | Operations / Intake | Inspect pull requests, branches, checks, reviews and freshness |
| Snapshot Normalizer | Evidence | Inspect normalized evidence and reject stale/ambiguous data |
| Merge Gate | Eligibility | Explain allow/deny decisions and stable reason codes |
| Change Graph | Dependencies | Explore affected paths and dependency relationships |
| Queue Planner | Queue | Preview order, leases, conflicts and test plans |
| GitHub Actuator | Approved Actions | Request auto-merge only after explicit confirmation |
| Reconciler | Fleet / Reconciliation | Distinguish requested, accepted, queued, cancelled and merged |
| Decision Receipt | Receipts | Inspect policy version, evidence, action and observed result |
| Administration | Registries | Validate/list checks and CLI entries; expose retire/cleanup only with dry-run and exact confirmation |

## Full command reachability

The UI command registry must be derived from the actual `samctl` parser, not maintained as an incomplete second list. Each CLI subcommand must have a native UI action or an explicit reason why it is infrastructure-only. Parameterized commands need typed forms; destructive or remote commands need preview, confirmation and a receipt. The current `DESKTOP_ACTIONS` list is smaller than the CLI surface and must be reconciled.

## Native and policy rules

- Keep the desktop UI in Tk/ttk; do not add a browser/WebView runtime.
- The single production mutation path is the GitHub Actuator.
- Never force-merge or bypass branch protection. GitHub remains authoritative.
- Missing, stale or ambiguous evidence fails closed.
- CLI, desktop and automation share one policy implementation; no UI-side merge eligibility logic.

## Completion gate

Compare every parser command and application service to the UI registry. Require 100% reachability for implemented operator actions, safe argument forms, explicit remote-write confirmation, event/decision receipts, offline/failure handling and conformance tests.