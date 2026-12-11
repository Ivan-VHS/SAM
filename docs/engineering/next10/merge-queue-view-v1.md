# NEXT-10 — SAM merge queue semantic view v1

## Known / Inferred / Unknown

**Known**
- SAM has one canonical Reaper merge policy, a fleet adapter that requests auto-merge only, human approval and CI gates, and multiple independently tested language adapters.

**Boundary**
- The view can inspect and plan. Any auto-merge request goes through the existing GitHub adapter and policy. The interface never performs immediate merge, force-push, check bypass or review bypass.

**Unknown**
- The native toolkit and exact renderer path exercised in every supported deployment.
- Whether platform accessibility APIs and full input routing are available on all targets.
- No pixel-level or end-to-end host integration is claimed by a semantic Reaper view model.

## Ten-stage rolling forecast

| # | Stage / outcome | Reason and dependency | Acceptance evidence | Risk / contingency | Confidence | Status |
|---|---|---|---|---|---|---|
| 1 | Inspect canonical merge policy and host side-effect boundary | Identify what SAM may display and request | README, Reaper policy, adapter and existing tests | Do not add a second merge controller | High | Verified |
| 2 | Add merge-queue workspace semantic tree | Expose fleet, queue, checks, reviews, policy, risk and audit | Eleven nodes and nine navigation entries | UI is not the policy source of truth | High | Implemented |
| 3 | Add queue eligibility projection tests | Mirror required PR facts for display only | Open/draft/checks/approval/threads/intent/labels fixtures | Projection must not replace host checks | High | Written; not run |
| 4 | Bind fleet and PR data views | Connect to existing read-only repository queries | Stable repository and PR identifiers | Only explicit allow-list targets | Medium | Predicted |
| 5 | Connect checks and review inspectors | Expose missing/pending/failed states without greenwashing | Negative and ambiguous status fixtures | Fail closed for absent evidence | High | Predicted |
| 6 | Connect risk/dependency graph | Reuse existing planning primitives | Graph consistency and affected-set tests | Do not infer approval from risk score | Medium | Predicted |
| 7 | Add host adapter request preview | Show exact auto-merge request before dispatch | Explicit consent and audit receipt tests | No gh pr merge immediate path | High | Predicted |
| 8 | Add keyboard/accessibility flows | Make review reasons and blockers visible to assistive technology | Focus and accessible-description checks | Host toolkit unknown | Medium | Predicted |
| 9 | Run Reaper and adapter regression matrix | Verify UI cannot weaken canonical policy | Reaper checks plus Go/TS/Rust/etc tests | Only available toolchains can be claimed | Medium | Predicted |
| 10 | Publish maturity and operator guide | Clarify semantic view versus deployed frontend | Build logs, test reports and rollback steps | No deployed GUI claim without deployment evidence | High | Predicted |

## Current milestone

The local semantic view source and regression fixtures have been added to the task branch. A Reaper executable was not present in the current execution environment, so runtime checks are still pending; no test pass is claimed here. Native rendering and host event dispatch remain later integration stages.
