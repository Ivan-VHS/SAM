# SAM — Merge Control Room Experience v1

**Status:** experience specification / proposed UI behavior.  
**Scope:** pull-request eligibility, review/check evidence, queue planning, auto-merge requests and host reconciliation.  
**Revision:** 2026-12-28.  
**Authority:** complements contracts/merge_gate.v1.json, Reaper's canonical merge policy and the existing read-only browser workbench. The current UI remains a local fixture evaluator unless a separately documented host adapter is invoked.

## 1. Product translation

The Noir Player idea of contextual density becomes a **merge-decision control room**. The primary object is not a generic KPI dashboard; it is the selected pull request and the evidence that makes its merge eligibility true, false or unknown.

A reviewer should understand the current decision in one glance, then open the exact evidence behind it. The visual system must make blocked, waiting and eligible states unmistakable without suggesting that a visual green state itself performs a merge.

## 2. Workspace anatomy

| Region | Responsibility | Visibility rule |
|---|---|---|
| Fleet header | Configured repositories, last sync and aggregate attention count | Compact; never implies live data without a successful refresh |
| Pull-request list | Repository, PR number, title, draft/open state and eligibility | Primary work surface; filters preserve the evidence state |
| Queue lane | Planned order, blockers and dependency/conflict notes | Shows a proposal, not a guaranteed host merge order |
| Eligibility inspector | Reviews, required checks, threads, policy result and reason codes | Opens for the selected PR |
| Decision receipt | Idempotency key, policy revision, timestamps and host response | Visible after any request/reconciliation |
| Action rail | Review/refresh and the single approved auto-merge request action | Controls follow the canonical policy and host capability |

The selected PR identity stays pinned while evidence tabs change. Avoid separate cards that repeat the same title, repository and status.

## 3. Contextual behavior

- **List scan:** show the current eligibility and one concise reason. Do not bury the blocking check in a tooltip.
- **PR selected:** show required reviews, approvals, required status checks, unresolved threads and policy version in the inspector.
- **Evidence stale or missing:** show “unknown / refresh required”, never infer success from absence.
- **Queue view:** display planned order and conflict notes. A queue position is advisory until the host confirms the relevant state.
- **Eligible PR:** expose the request-auto-merge action only when all canonical checks pass and the connected actuator is available.
- **Request pending:** lock duplicate submission by idempotency key and display the request receipt.
- **Host reconciliation:** distinguish request accepted, auto-merge enabled, merged by GitHub, closed without merge and failed reconciliation.
- **Fixture mode:** keep a persistent “Local fixture — no GitHub request is sent” label.

## 4. Decision vocabulary

| Label | Meaning |
|---|---|
| **Blocked** | A known required condition failed |
| **Awaiting evidence** | Required data is missing, stale or not yet resolved |
| **Eligible** | Canonical policy evaluated all required evidence as passing |
| **Request pending** | A request is in progress or awaiting host response |
| **Auto-merge requested** | GitHub accepted the auto-merge request |
| **Merged by GitHub** | The host reports the pull request merged |
| **Closed without merge** | Host state confirms closure without merge |
| **Reconciliation needed** | Local and host state do not yet agree |

Do not use “Merged” for “Eligible”, “Request queued” or “Auto-merge requested”.

## 5. Visual language

- Preserve SAM's existing black/white/signal-yellow semantic profile and shared IVHS tokens.
- Use the signal accent for the selected item, primary action and active focus only; do not color every card or status.
- Display check/review evidence as aligned rows with explicit labels, timestamps and source.
- Use monospaced numerals for PR numbers, queue positions, commit identifiers and timestamps.
- Use a text label plus icon/shape for every status. A warning or block must remain understandable in monochrome.
- Motion is limited to list insertion, focus and state-transition feedback; never animate an eligibility result before the policy response arrives.

## 6. Trust and operational boundaries

- SAM requests GitHub auto-merge. It must not perform an immediate merge or bypass branch protection, approvals or required checks.
- Reaper remains the canonical owner of readable policy semantics; the versioned merge-gate contract remains the machine-readable execution boundary.
- Keep one production GitHub actuator. UI fixtures and alternative adapters are not additional production controllers.
- Every external side effect needs an idempotency key and an auditable receipt.
- A successful API response is a host acknowledgement, not proof that the PR later merged.
- Show the last successful sync and the age of every evidence group. If freshness cannot be established, fail closed.

## 7. Microcopy

| Situation | Preferred text |
|---|---|
| Fixture mode | “Local fixture — no GitHub request is sent.” |
| Missing checks | “Awaiting evidence: required status checks are not available.” |
| Blocked PR | “Blocked by {reason}. Resolve the requirement before requesting auto-merge.” |
| Eligible | “Eligible under policy {version}. GitHub branch rules still apply.” |
| Confirm request | “Request GitHub auto-merge for {repository}#{number}.” |
| Request accepted | “Auto-merge request accepted by GitHub. Final merge is not confirmed.” |
| Reconciliation gap | “Host state is not yet reconciled. Refresh before taking another action.” |
| Merged | “Merged by GitHub · {timestamp} · {commit}.” |

## 8. Acceptance checklist

- [ ] A three-second scan exposes the selected repository/PR and its current eligibility.
- [ ] Every blocker links to the evidence that caused it.
- [ ] Missing or stale evidence never produces an eligible state.
- [ ] Fixture mode is visually explicit and has no network side effects.
- [ ] The only production action is the approved auto-merge request path.
- [ ] Duplicate requests are bounded by idempotency and receipt state.
- [ ] Request acceptance and final GitHub merge are separate states.
- [ ] Keyboard navigation, focus, reduced motion and narrow layouts are verified.
- [ ] Screenshots cover blocked, awaiting-evidence, eligible, pending-request and reconciled states.

**Implementation rule:** the workbench's visual status is a projection of policy and host evidence, never an alternate merge authority.
